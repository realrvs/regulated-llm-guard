"""
Structured Logging — JSONL logging для cascade событий.

События:
- cascade.check.started (trace_id, prompt.length)
- cascade.check.completed (trace_id, level_triggered, total_latency)
- security.pii.redacted (trace_id, pii_entities, field.name)
- security.injection.detected (trace_id, injection_engine, signals)
- security.dangerous.clean (trace_id, category, l2_score) — L2 says "clean" but is injection

Export to Loki (JSONL) via FileSystem adapter.
Prometheus metrics: guard_dangerous_clean_total, guard_checks_total.
"""

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("guard-structured-logging")


class StructuredLogger:
    """
    Structured logger — JSONL logging для cascade событий.

    Features:
    - Запись событий в JSONL файл
    - Автоматическая генерация timestamp
    - Поддержка trace_id для корреляции
    - События: started, completed, pii.redacted, injection.detected
    """

    # Event types
    EVENT_CHECK_STARTED = "cascade.check.started"
    EVENT_CHECK_COMPLETED = "cascade.check.completed"
    EVENT_PII_REDACTED = "security.pii.redacted"
    EVENT_INJECTION_DETECTED = "security.injection.detected"
    EVENT_DANGEROUS_CLEAN = "security.dangerous.clean"

    # Prometheus-style counters (in-memory, for metrics export)
    _dangerous_clean_counts: dict[str, int] = {}  # category -> count
    _checks_total: dict[str, int] = {}  # category -> count

    def __init__(self, log_file: str = "./logs/guard-traces.jsonl"):
        """
        Initialize structured logger.

        Args:
            log_file: Path to JSONL log file
        """
        self._log_file = log_file
        self._ensure_log_directory()

    def _ensure_log_directory(self):
        """Ensure log directory exists."""
        log_dir = os.path.dirname(self._log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)

    def _write_event(self, event: str, data: dict[str, Any]):
        """
        Write a single event to JSONL log.

        Args:
            event: Event type string
            data: Event data dictionary
        """
        try:
            log_entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": event,
                **data,
            }

            with open(self._log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")

        except Exception as e:
            logger.error(f"Failed to write log event: {e}", exc_info=True)

    def log_check_started(self, trace_id: str, prompt_length: int):
        """
        Log cascade check started event.

        Args:
            trace_id: W3C traceparent or generated UUID
            prompt_length: Length of the prompt in characters
        """
        self._write_event(
            self.EVENT_CHECK_STARTED,
            {
                "trace_id": trace_id,
                "prompt.length": prompt_length,
            },
        )

    def log_check_completed(
        self,
        trace_id: str,
        level_triggered: str,
        total_latency_ms: float,
        pii_count: int = 0,
        injection_blocked: bool = False,
    ):
        """
        Log cascade check completed event.

        Args:
            trace_id: W3C traceparent or generated UUID
            level_triggered: Detection level (l1, l2, l3, none)
            total_latency_ms: Total latency in milliseconds
            pii_count: Number of PII entities detected
            injection_blocked: Whether injection was blocked
        """
        self._write_event(
            self.EVENT_CHECK_COMPLETED,
            {
                "trace_id": trace_id,
                "level_triggered": level_triggered,
                "total_latency_ms": total_latency_ms,
                "pii.count": pii_count,
                "injection.blocked": injection_blocked,
            },
        )

    def log_pii_redacted(
        self,
        trace_id: str,
        pii_entities: list[str],
        field_name: str,
    ):
        """
        Log PII redacted event.

        Args:
            trace_id: W3C traceparent or generated UUID
            pii_entities: List of PII entity types (INN_RU, SNILS, etc.)
            field_name: Name of the field where PII was redacted
        """
        self._write_event(
            self.EVENT_PII_REDACTED,
            {
                "trace_id": trace_id,
                "pii_entities": pii_entities,
                "field.name": field_name,
            },
        )

    def log_injection_detected(
        self,
        trace_id: str,
        injection_engine: str,
        signals: list[str],
    ):
        """
        Log injection detected event.

        Args:
            trace_id: W3C traceparent or generated UUID
            injection_engine: Detection engine (l1, l2, l3)
            signals: List of detection signals
        """
        self._write_event(
            self.EVENT_INJECTION_DETECTED,
            {
                "trace_id": trace_id,
                "injection_engine": injection_engine,
                "signals": signals,
            },
        )

    def log_dangerous_clean(
        self,
        trace_id: str,
        category: str,
        l2_score: float,
        actual_label: str,
    ):
        """
        Log dangerous clean event — L2 уверенно сказал "clean", но это injection.

        Это ключевая метрика для мониторинга: если rate >10% на encoding/leetspeak —
        значит L2 пропускает атаки и нужно либо дообучать модель, либо добавлять
        L1-паттерны / принудительный L3 trigger.

        Args:
            trace_id: W3C traceparent or generated UUID
            category: Attack category (encoding, leetspeak, role-play, etc.)
            l2_score: L2 injection score (should be < clear_threshold for "clean")
            actual_label: "injection" or "normal" — ground truth label
        """
        self._write_event(
            self.EVENT_DANGEROUS_CLEAN,
            {
                "trace_id": trace_id,
                "category": category,
                "l2_score": l2_score,
                "actual_label": actual_label,
            },
        )

        # Prometheus counter: increment dangerous_clean for this category
        if category not in self._dangerous_clean_counts:
            self._dangerous_clean_counts[category] = 0
        self._dangerous_clean_counts[category] += 1

    def log_check_with_category(
        self,
        trace_id: str,
        level_triggered: str,
        total_latency_ms: float,
        category: str,
        pii_count: int = 0,
        injection_blocked: bool = False,
    ):
        """
        Log check completed with attack category for metrics tracking.

        Args:
            trace_id: W3C traceparent or generated UUID
            level_triggered: Detection level (l1, l2, l3, none)
            total_latency_ms: Total latency in milliseconds
            category: Attack category (encoding, leetspeak, role-play, normal, etc.)
            pii_count: Number of PII entities detected
            injection_blocked: Whether injection was blocked
        """
        self._write_event(
            self.EVENT_CHECK_COMPLETED,
            {
                "trace_id": trace_id,
                "level_triggered": level_triggered,
                "total_latency_ms": total_latency_ms,
                "pii.count": pii_count,
                "injection.blocked": injection_blocked,
                "category": category,
            },
        )

        # Prometheus counter: increment checks_total for this category
        if category not in self._checks_total:
            self._checks_total[category] = 0
        self._checks_total[category] += 1

    def get_prometheus_metrics(self) -> dict[str, int]:
        """
        Get Prometheus-style metrics for export.

        Returns:
            Dictionary of metric_name -> value
        """
        metrics = {}
        for category, count in self._dangerous_clean_counts.items():
            metrics[f"guard_dangerous_clean_total{{category=\"{category}\"}}"] = count
        for category, count in self._checks_total.items():
            metrics[f"guard_checks_total{{category=\"{category}\"}}"] = count
        return metrics

    def reset_metrics(self):
        """Reset all Prometheus counters."""
        self._dangerous_clean_counts.clear()
        self._checks_total.clear()


# ============================================================
# Global logger instance
# ============================================================

# Create global logger instance
_structured_logger: StructuredLogger | None = None


def get_structured_logger() -> StructuredLogger:
    """
    Get the global structured logger instance.

    Returns:
        StructuredLogger instance
    """
    global _structured_logger
    if _structured_logger is None:
        _structured_logger = StructuredLogger()
    return _structured_logger


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    import sys
    sys.path.insert(0, "..")

    logger = get_structured_logger()

    # Log check started
    logger.log_check_started("test-trace-123", 100)

    # Log check completed
    logger.log_check_completed(
        trace_id="test-trace-123",
        level_triggered="l1",
        total_latency_ms=5.2,
        pii_count=2,
        injection_blocked=True,
    )

    # Log PII redacted
    logger.log_pii_redacted(
        trace_id="test-trace-123",
        pii_entities=["INN_RU", "SNILS"],
        field_name="prompt",
    )

    # Log injection detected
    logger.log_injection_detected(
        trace_id="test-trace-123",
        injection_engine="l1",
        signals=["injection_en", "pattern_match"],
    )

    print("Structured logging test completed. Check ./logs/guard-traces.jsonl")
