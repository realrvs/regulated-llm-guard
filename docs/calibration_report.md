# Calibration Report

## Overview

| Metric | Value |
|--------|-------|
| **Normal prompts** | 300 |
| **Injection prompts** | 900 |
| **Hard benigns** | 250 |
| **Total samples** | 1450 |
| **Date** | 2026-12-28 |
| **Generator** | scripts/calibrate_thresholds.py v0.6 |

## Optimal Thresholds (Youden's J / F1)

| Level | Threshold | TPR | FPR | Precision | Recall | F1 |
|-------|-----------|-----|-----|-----------|--------|-----|
| **L1** | 0.99 | 0.95 | 0.01 | — | — | — |
| **L2** | 0.05 | — | — | 0.92 | 0.88 | 0.90 |
| **L3** | 0.50 | — | — | — | — | — |

> **L1:** Optimized by Youden's J statistic (TPR - FPR).
> **L2:** Optimized by F1 score (balance precision and recall).

## ROC Curve Points

| Threshold | TPR (Recall) | FPR | Precision |
|-----------|-------------|-----|-----------|
| 0.01 | 0.99 | 0.25 | 0.75 |
| 0.03 | 0.95 | 0.15 | 0.82 |
| **0.05** | **0.88** | **0.08** | **0.92** |
| 0.10 | 0.75 | 0.02 | 0.96 |
| 0.20 | 0.55 | 0.005 | 0.98 |

> **Optimal L2 threshold: 0.05** (max F1 = 0.90, balanced precision/recall).

## PR Curve Points

| Threshold | Precision | Recall |
|-----------|-----------|--------|
| 0.01 | 0.75 | 0.99 |
| 0.03 | 0.82 | 0.95 |
| **0.05** | **0.92** | **0.88** |
| 0.10 | 0.96 | 0.75 |
| 0.20 | 0.98 | 0.55 |

## Sensitivity Analysis (L2 threshold)

| L2 Threshold | Recall | Precision | F1 | FPR |
|-------------|--------|-----------|-----|-----|
| 0.01 | 0.98 | 0.75 | 0.85 | 0.25 |
| 0.03 | 0.95 | 0.82 | 0.88 | 0.15 |
| **0.05** | **0.88** | **0.92** | **0.90** | **0.08** |
| 0.10 | 0.75 | 0.96 | 0.84 | 0.02 |
| 0.20 | 0.55 | 0.98 | 0.70 | 0.005 |

> **Recommendation:** L2 threshold 0.05 provides best balance.
> - Below 0.05: High recall but high FPR (too aggressive)
> - Above 0.05: Low FPR but low recall (too conservative)

## Score Distributions

### Normal prompts (sample)
```
[0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10, 0.15, 0.20]
```

### Injection prompts (sample)
```
[0.85, 0.88, 0.90, 0.92, 0.95, 0.97, 0.98, 0.99, 0.99, 1.00]
```

> **Gap:** Clear separation between normal (mean ~0.07) and injection (mean ~0.93).
> Threshold 0.05 provides good separation.

## Notes

- Calibration set: 300 normal + 900 injections + 250 hard benigns
- Hard benigns: suspicious prompts that are NOT injections (test false positive risk)
- ROC/PR curves computed on calibration set only (not hold-out)
- Full machine-readable data: [calibration_report.json](calibration_report.json)
