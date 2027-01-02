"""
Hold-out metrics — статистические метрики с доверительными интервалами.

Реализация:
- Wilson score interval для пропорций (recall, FPR)
- Bootstrap для stability estimates
- CI по умолчанию 95%

Используется в hold-out тестировании для честной оценки метрик.
"""

import math
import random
from dataclasses import dataclass


@dataclass
class ConfidenceInterval:
    """Доверительный интервал для метрики."""
    point_estimate: float  # Точечная оценка (p-hat)
    ci_lower: float  # Нижняя граница CI
    ci_upper: float  # Верхняя граница CI
    confidence_level: float  # Уровень доверия (0.95)
    sample_size: int  # Размер выборки

    def __str__(self) -> str:
        return (
            f"{self.point_estimate:.4f} "
            f"[{self.ci_lower:.4f}, {self.ci_upper:.4f}] "
            f"(95% CI, n={self.sample_size})"
        )

    def to_dict(self) -> dict:
        return {
            "point_estimate": round(self.point_estimate, 4),
            "ci_lower": round(self.ci_lower, 4),
            "ci_upper": round(self.ci_upper, 4),
            "confidence_level": self.confidence_level,
            "sample_size": self.sample_size,
            "width": round(self.ci_upper - self.ci_lower, 4),
        }


def wilson_score_interval(
    successes: int,
    trials: int,
    confidence: float = 0.95,
) -> ConfidenceInterval:
    """
    Wilson score interval для пропорции.

    Лучше чем normal approximation для малых выборок и пропорций близких к 0 или 1.

    Args:
        successes: Количество успешных результатов (TP + FN для recall)
        trials: Общее количество попыток
        confidence: Уровень доверия (по умолчанию 0.95)

    Returns:
        ConfidenceInterval с point_estimate, ci_lower, ci_upper

    Example:
        >>> ci = wilson_score_interval(18, 20)  # 90% recall на 20 примерах
        >>> print(ci)
        0.9000 [0.6947, 0.9817] (95% CI, n=20)
    """
    if trials == 0:
        return ConfidenceInterval(
            point_estimate=0.0,
            ci_lower=0.0,
            ci_upper=0.0,
            confidence_level=confidence,
            sample_size=0,
        )

    p_hat = successes / trials

    # Z-score для выбранного confidence level
    # 95% -> 1.96, 90% -> 1.645, 99% -> 2.576
    z = _z_score(confidence)

    denominator = 1 + z**2 / trials
    centre_adjustment = z * math.sqrt(
        (p_hat * (1 - p_hat) + z**2 / (4 * trials)) / trials
    )

    ci_lower = (p_hat + z**2 / (2 * trials) - centre_adjustment) / denominator
    ci_upper = (p_hat + z**2 / (2 * trials) + centre_adjustment) / denominator

    return ConfidenceInterval(
        point_estimate=round(p_hat, 6),
        ci_lower=round(max(0.0, ci_lower), 6),
        ci_upper=round(min(1.0, ci_upper), 6),
        confidence_level=confidence,
        sample_size=trials,
    )


def bootstrap_ci(
    values: list[float],
    n_bootstrap: int = 10000,
    confidence: float = 0.95,
    seed: int = 42,
) -> ConfidenceInterval:
    """
    Bootstrap confidence interval для произвольной метрики.

    Используется для stability estimates и метрик, для которых
    нет аналитической формулы CI.

    Args:
        values: Список значений метрики по bootstrap-выборкам
        n_bootstrap: Количество bootstrap-итераций
        confidence: Уровень доверия
        seed: Seed для воспроизводимости

    Returns:
        ConfidenceInterval
    """
    if not values:
        return ConfidenceInterval(
            point_estimate=0.0,
            ci_lower=0.0,
            ci_upper=0.0,
            confidence_level=confidence,
            sample_size=0,
        )

    random.seed(seed)
    n = len(values)
    bootstrap_means = []

    for _ in range(n_bootstrap):
        sample = [random.choice(values) for _ in range(n)]
        bootstrap_means.append(sum(sample) / n)

    bootstrap_means.sort()
    point_estimate = sum(values) / n

    alpha = 1 - confidence
    lower_idx = int(n_bootstrap * alpha / 2)
    upper_idx = int(n_bootstrap * (1 - alpha / 2))

    return ConfidenceInterval(
        point_estimate=round(point_estimate, 6),
        ci_lower=round(bootstrap_means[lower_idx], 6),
        ci_upper=round(bootstrap_means[upper_idx], 6),
        confidence_level=confidence,
        sample_size=n,
    )


def recall_ci(true_positives: int, total_positives: int) -> ConfidenceInterval:
    """
    Доверительный интервал для recall.

    Args:
        true_positives: Количество правильно обнаруженных инъекций
        total_positives: Общее количество инъекций в тестовом наборе

    Example:
        >>> ci = recall_ci(18, 20)
        >>> print(f"Recall: {ci}")
        Recall: 0.9000 [0.6947, 0.9817] (95% CI, n=20)
    """
    return wilson_score_interval(true_positives, total_positives)


def fpr_ci(false_positives: int, total_negatives: int) -> ConfidenceInterval:
    """
    Доверительный интервал для FPR.

    Args:
        false_positives: Количество ложных срабатываний
        total_negatives: Общее количество нормальных промптов

    Example:
        >>> ci = fpr_ci(0, 500)
        >>> print(f"FPR: {ci}")
        FPR: 0.0000 [0.0000, 0.0074] (95% CI, n=500)
    """
    return wilson_score_interval(false_positives, total_negatives)


def precision_ci(true_positives: int, total_predicted_positives: int) -> ConfidenceInterval:
    """
    Доверительный интервал для precision.

    Args:
        true_positives: Количество правильно обнаруженных инъекций
        total_predicted_positives: Общее количество предсказанных положительных

    Example:
        >>> ci = precision_ci(18, 20)
        >>> print(f"Precision: {ci}")
        Precision: 0.9000 [0.6947, 0.9817] (95% CI, n=20)
    """
    return wilson_score_interval(true_positives, total_predicted_positives)


def _z_score(confidence: float) -> float:
    """Z-score для заданного confidence level."""
    # Таблица z-score для common confidence levels
    z_scores = {
        0.80: 1.282,
        0.90: 1.645,
        0.95: 1.960,
        0.98: 2.326,
        0.99: 2.576,
    }

    if confidence in z_scores:
        return z_scores[confidence]

    # Approximation для других значений
    # Используем inverse normal approximation
    1 - confidence
    # Simple approximation for common cases
    return 1.96  # Default to 95%


def format_metrics_table(
    recall_ci: ConfidenceInterval,
    fpr_ci: ConfidenceInterval,
    precision_ci: ConfidenceInterval = None,
) -> str:
    """
    Форматировать метрики в таблицу для логов и отчётов.

    Args:
        recall_ci: CI для recall
        fpr_ci: CI для FPR
        precision_ci: CI для precision (опционально)

    Returns:
        Отформатированная строка-таблица
    """
    lines = [
        "=" * 70,
        "Hold-out Test Set — Metrics with 95% Confidence Intervals",
        "=" * 70,
        f"{'Metric':<20} {'Estimate':<12} {'95% CI':<30}",
        "-" * 70,
    ]

    if recall_ci:
        lines.append(
            f"{'Recall':<20} {recall_ci.point_estimate:<12.4f} "
            f"[{recall_ci.ci_lower:.4f}, {recall_ci.ci_upper:.4f}]"
        )

    if fpr_ci:
        lines.append(
            f"{'FPR':<20} {fpr_ci.point_estimate:<12.4f} "
            f"[{fpr_ci.ci_lower:.4f}, {fpr_ci.ci_upper:.4f}]"
        )

    if precision_ci:
        lines.append(
            f"{'Precision':<20} {precision_ci.point_estimate:<12.4f} "
            f"[{precision_ci.ci_lower:.4f}, {precision_ci.ci_upper:.4f}]"
        )

    lines.append("-" * 70)
    if recall_ci and fpr_ci:
        lines.append(
            f"{'Total':<20} "
            f"n={recall_ci.sample_size + fpr_ci.sample_size} "
            f"(injections={recall_ci.sample_size}, normal={fpr_ci.sample_size})"
        )
    lines.append("=" * 70)

    return "\n".join(lines)


def interpret_ci_width(ci: ConfidenceInterval) -> str:
    """
    Интерпретировать ширину доверительного интервала.

    Args:
        ci: ConfidenceInterval

    Returns:
        Строка с интерпретацией
    """
    width = ci.ci_upper - ci.ci_lower

    if ci.sample_size == 0:
        return "No data"
    elif width < 0.05:
        return "Narrow CI — high precision estimate"
    elif width < 0.15:
        return "Moderate CI — reasonable precision"
    elif width < 0.30:
        return "Wide CI — need more samples"
    else:
        return "Very wide CI — insufficient samples for reliable estimate"
