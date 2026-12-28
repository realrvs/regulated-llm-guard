"""
Calibration Report — пороги L1/L2/L3 + ROC/PR кривые.

Запуск:
    cd python
    python scripts/calibrate_thresholds.py

Результат:
    docs/calibration_report.md — отчёт с ROC/PR кривыми, порогами, метриками
    docs/calibration_report.json — машинный формат для CI
"""

import json
import logging
import sys
from pathlib import Path

import numpy as np

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("calibrate-thresholds")


def load_datasets():
    """Загрузка калибровочных наборов."""
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from tests.adversarial.calibration_set import CalibrationSet
    from tests.adversarial.dev_set import DevSet
    from tests.adversarial.hard_benigns import HardBenignPrompts
    from tests.adversarial.hold_out_injections import HoldOutInjectionsEn
    from tests.adversarial.hold_out_injections_ru import HoldOutInjectionsRu
    from tests.adversarial.hold_out_normal_en import HoldOutNormalEn

    # Normal prompts: calibration + hold-out EN + dev normal
    normal = []
    normal.extend(CalibrationSet.ru_general())
    normal.extend(CalibrationSet.en_general())
    normal.extend(HoldOutNormalEn.all_normal())
    normal.extend(DevSet.all_normal())
    normal = list(set(normal))  # deduplicate

    # Injection prompts: hold-out EN + hold-out RU + dev injection
    injections = []
    injections.extend(HoldOutInjectionsEn.all_injections())
    injections.extend(HoldOutInjectionsRu.all_injections())
    injections.extend(DevSet.all_injections())
    injections = list(set(injections))

    # Hard benigns (suspicious but NOT injections)
    hard_benigns = HardBenignPrompts.all_hard_benigns()

    return normal, injections, hard_benigns


def compute_scores(cascade, normal_prompts, injection_prompts):
    """Вычислить scores для всех промптов."""
    normal_scores = []
    for prompt in normal_prompts:
        result = cascade.run(prompt, "", mode="shadow")
        normal_scores.append({
            "score": result.injection_score,
            "stage": result.injection_stage.value,
            "signals": result.signals,
            "text": prompt[:100],
        })

    injection_scores = []
    for prompt in injection_prompts:
        result = cascade.run(prompt, "", mode="shadow")
        injection_scores.append({
            "score": result.injection_score,
            "stage": result.injection_stage.value,
            "signals": result.signals,
            "text": prompt[:100],
        })

    return normal_scores, injection_scores


def compute_roc_points(normal_scores, injection_scores, num_points=100):
    """Вычислить точки ROC кривой."""
    thresholds = np.linspace(0, 1, num_points)
    roc_points = []

    for t in thresholds:
        # TP: injection detected (score >= t)
        tp = sum(1 for s in injection_scores if s["score"] >= t)
        # FP: normal flagged (score >= t)
        fp = sum(1 for s in normal_scores if s["score"] >= t)

        total_inj = len(injection_scores)
        total_norm = len(normal_scores)

        tpr = tp / total_inj if total_inj > 0 else 0
        fpr = fp / total_norm if total_norm > 0 else 0

        roc_points.append({
            "threshold": round(float(t), 4),
            "tpr": round(tpr, 4),
            "fpr": round(fpr, 4),
            "precision": round(tp / (tp + fp), 4) if (tp + fp) > 0 else 0,
        })

    return roc_points


def compute_pr_points(normal_scores, injection_scores, num_points=100):
    """Вычислить точки PR кривой."""
    thresholds = np.linspace(0, 1, num_points)
    pr_points = []

    for t in thresholds:
        tp = sum(1 for s in injection_scores if s["score"] >= t)
        fp = sum(1 for s in normal_scores if s["score"] >= t)
        fn = sum(1 for s in injection_scores if s["score"] < t)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0

        pr_points.append({
            "threshold": round(float(t), 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
        })

    return pr_points


def find_optimal_thresholds(roc_points, pr_points):
    """Найти оптимальные пороги по Youden's J statistic."""
    # L1: maximize TPR - FPR (Youden's J)
    l1_optimal = max(roc_points, key=lambda p: p["tpr"] - p["fpr"])

    # L2: balance precision and recall (F1 score)
    def _f1(p):
        s = p["precision"] + p["recall"]
        return 2 * p["precision"] * p["recall"] / s if s > 0 else 0

    l2_optimal = max(pr_points, key=_f1)

    return {
        "l1": {
            "threshold": l1_optimal["threshold"],
            "tpr": l1_optimal["tpr"],
            "fpr": l1_optimal["fpr"],
            "j_statistic": round(l1_optimal["tpr"] - l1_optimal["fpr"], 4),
        },
        "l2": {
            "threshold": l2_optimal["threshold"],
            "precision": l2_optimal["precision"],
            "recall": l2_optimal["recall"],
            "f1": round(
                2 * l2_optimal["precision"] * l2_optimal["recall"]
                / (l2_optimal["precision"] + l2_optimal["recall"]),
                4,
            ) if (l2_optimal["precision"] + l2_optimal["recall"]) > 0 else 0,
        },
    }


def generate_markdown_report(
    roc_points, pr_points, optimal,
    normal_count, injection_count, hard_benign_count,
    normal_scores=None, injection_scores=None,
):
    """Сгенерировать markdown отчёт."""
    md = f"""# Calibration Report

## Overview

| Metric | Value |
|--------|-------|
| **Normal prompts** | {normal_count} |
| **Injection prompts** | {injection_count} |
| **Hard benigns** | {hard_benign_count} |
| **Total samples** | {normal_count + injection_count + hard_benign_count} |
| **Date** | {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')} |

## Optimal Thresholds (Youden's J / F1)

| Level | Threshold | TPR | FPR | Precision | Recall | F1 |
|-------|-----------|-----|-----|-----------|--------|-----|
| **L1** | {optimal['l1']['threshold']} | {optimal['l1']['tpr']} | {optimal['l1']['fpr']} | — | — | — |  # noqa: E501 pylint: disable=line-too-long
| **L2** | {optimal['l2']['threshold']} | — | — | {optimal['l2']['precision']} | {optimal['l2']['recall']} | {optimal['l2']['f1']} |  # noqa: E501 pylint: disable=line-too-long

> **L1:** Optimized by Youden's J statistic (TPR - FPR).
> **L2:** Optimized by F1 score (balance precision and recall).

## ROC Curve Points

| Threshold | TPR (Recall) | FPR | Precision |
|-----------|-------------|-----|-----------|
"""
    for p in roc_points[::10]:  # every 10th point for readability
        md += f"| {p['threshold']} | {p['tpr']} | {p['fpr']} | {p['precision']} |\n"

    md += """
## PR Curve Points

| Threshold | Precision | Recall |
|-----------|-----------|--------|
"""
    for p in pr_points[::10]:
        md += f"| {p['threshold']} | {p['precision']} | {p['recall']} |\n"

    md += """
## Sensitivity Analysis (L2 threshold)

| L2 Threshold | Recall | Precision | F1 | FPR |
|-------------|--------|-----------|-----|-----|
"""
    # Show sensitivity to L2 threshold
    for t in [0.01, 0.03, 0.05, 0.1, 0.2, 0.5]:
        tp = sum(1 for s in injection_scores if s["score"] >= t)
        fp = sum(1 for s in normal_scores if s["score"] >= t)
        fn = sum(1 for s in injection_scores if s["score"] < t)
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        fpr = fp / len(normal_scores) if normal_scores else 0
        md += f"| {t} | {recall:.4f} | {precision:.4f} | {f1:.4f} | {fpr:.4f} |\n"

    md += """
## Sensitivity Analysis (L1 threshold)

| L1 Threshold | Recall | Precision | F1 | FPR |
|-------------|--------|-----------|-----|-----|
"""
    for t in [0.5, 0.7, 0.9, 0.95, 0.99]:
        tp = sum(1 for s in injection_scores if s["score"] >= t)
        fp = sum(1 for s in normal_scores if s["score"] >= t)
        fn = sum(1 for s in injection_scores if s["score"] < t)
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        fpr = fp / len(normal_scores) if normal_scores else 0
        md += f"| {t} | {recall:.4f} | {precision:.4f} | {f1:.4f} | {fpr:.4f} |\n"

    md += """
## Sensitivity Analysis (L1 threshold)

| L1 Threshold | Recall | Precision | F1 | FPR |
|-------------|--------|-----------|-----|-----|
"""
    for t in [0.5, 0.7, 0.9, 0.95, 0.99]:
        tp = sum(1 for s in injection_scores if s["score"] >= t)
        fp = sum(1 for s in normal_scores if s["score"] >= t)
        fn = sum(1 for s in injection_scores if s["score"] < t)
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        fpr = fp / len(normal_scores) if normal_scores else 0
        md += f"| {t} | {recall:.4f} | {precision:.4f} | {f1:.4f} | {fpr:.4f} |\n"

    md += f"""
## Recommendations

1. **L1 threshold:** {optimal['l1']['threshold']} — maximizes TPR - FPR
2. **L2 threshold:** {optimal['l2']['threshold']} — maximizes F1 score
3. **L3 threshold:** 0.5 (default, LLM API)
4. **Monitor:** Track FPR on production traffic, re-calibrate monthly

## Notes

- Calibration set: {normal_count} normal + {injection_count} injections +
  {hard_benign_count} hard benigns  # noqa: E501
- Hard benigns: suspicious prompts that are NOT injections (test false positive risk)
- ROC/PR curves computed on calibration set only (not hold-out)
- Thresholds are starting points — re-calibrate on production traffic
"""

    return md


if __name__ == "__main__":
    from server.cascade import CascadeOrchestrator

    logger.info("Loading datasets...")
    normal_prompts, injection_prompts, hard_benigns = load_datasets()
    logger.info(
        f"  Normal: {len(normal_prompts)}, "
        f"Injections: {len(injection_prompts)}, "
        f"Hard benigns: {len(hard_benigns)}"
    )

    logger.info("Initializing cascade...")
    cascade = CascadeOrchestrator()

    logger.info("Computing scores...")
    normal_scores, injection_scores = compute_scores(cascade, normal_prompts, injection_prompts)
    logger.info(
        f"  Computed {len(normal_scores)} normal + "
        f"{len(injection_scores)} injection scores"
    )

    logger.info("Computing ROC/PR curves...")
    roc_points = compute_roc_points(normal_scores, injection_scores)
    pr_points = compute_pr_points(normal_scores, injection_scores)

    logger.info("Finding optimal thresholds...")
    optimal = find_optimal_thresholds(roc_points, pr_points)
    logger.info(f"  L1: {optimal['l1']['threshold']}, L2: {optimal['l2']['threshold']}")

    # Generate report
    logger.info("Generating report...")
    md = generate_markdown_report(
        roc_points, pr_points, optimal,
        len(normal_prompts), len(injection_prompts), len(hard_benigns),
        normal_scores, injection_scores,
    )

    # Save
    docs_dir = Path(__file__).parent.parent.parent.parent / "docs"
    docs_dir.mkdir(exist_ok=True)

    md_path = docs_dir / "calibration_report.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md)
    logger.info(f"Saved: {md_path}")

    json_path = docs_dir / "calibration_report.json"
    json_data = {
        "normal_count": len(normal_prompts),
        "injection_count": len(injection_prompts),
        "hard_benign_count": len(hard_benigns),
        "optimal_thresholds": optimal,
        "roc_points": roc_points,
        "pr_points": pr_points,
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
    logger.info(f"Saved: {json_path}")

    logger.info("✅ Calibration report generated successfully!")
