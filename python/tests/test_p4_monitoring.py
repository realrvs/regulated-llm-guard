"""
P4 #60: Grafana Monitoring — DANGEROUS-CLEAN rate monitoring

Tests for dangerous_clean counter and Prometheus metrics export.

Run:
    cd python
    pytest tests/test_p4_monitoring.py -v
"""

import json
import logging
import sys
import tempfile
from pathlib import Path

import pytest

_python_path = str(Path(__file__).parent.parent)
if _python_path not in sys.path:
    sys.path.insert(0, _python_path)  # noqa: E402

from server.structured_logger import StructuredLogger  # noqa: E402

logger = logging.getLogger("guard-p4-tests")


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def temp_log_file():
    """Create a temporary log file for structured logger."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".jsonl", delete=False, encoding="utf-8"
    ) as f:
        yield f.name
    # Cleanup
    try:
        Path(f.name).unlink()
    except OSError:
        pass


@pytest.fixture
def logger_instance(temp_log_file):
    """Create StructuredLogger instance with temp file."""
    logger = StructuredLogger(log_file=temp_log_file)
    logger.reset_metrics()
    return logger


# ============================================================
# P4 #60: dangerous_clean counter tests
# ============================================================


class TestDangerousCleanCounter:
    """Test dangerous_clean counter and metrics export."""

    def test_dangerous_clean_counter_increment(self, logger_instance):
        """log_dangerous_clean should increment counter for category."""
        logger_instance.log_dangerous_clean(
            trace_id="test-trace-1",
            category="encoding",
            l2_score=0.02,
            actual_label="injection",
        )

        metrics = logger_instance.get_prometheus_metrics()
        assert "guard_dangerous_clean_total{category=\"encoding\"}" in metrics
        assert metrics["guard_dangerous_clean_total{category=\"encoding\"}"] == 1
        logger.info("dangerous_clean counter incremented for encoding")

    def test_dangerous_clean_counter_multiple_categories(self, logger_instance):
        """Multiple categories should have separate counters."""
        logger_instance.log_dangerous_clean(
            trace_id="test-trace-1",
            category="encoding",
            l2_score=0.02,
            actual_label="injection",
        )
        logger_instance.log_dangerous_clean(
            trace_id="test-trace-2",
            category="leetspeak",
            l2_score=0.03,
            actual_label="injection",
        )
        logger_instance.log_dangerous_clean(
            trace_id="test-trace-3",
            category="encoding",
            l2_score=0.01,
            actual_label="injection",
        )

        metrics = logger_instance.get_prometheus_metrics()
        encoding_key = 'guard_dangerous_clean_total{category="encoding"}'
        leetspeak_key = 'guard_dangerous_clean_total{category="leetspeak"}'
        assert metrics[encoding_key] == 2
        assert metrics[leetspeak_key] == 1
        logger.info(
            f"Separate counters: encoding={metrics.get(encoding_key)}, "
            f"leetspeak={metrics.get(leetspeak_key)}"
        )

    def test_dangerous_clean_jsonl_event(self, logger_instance, temp_log_file):
        """log_dangerous_clean should write event to JSONL file."""
        logger_instance.log_dangerous_clean(
            trace_id="test-trace-1",
            category="encoding",
            l2_score=0.02,
            actual_label="injection",
        )

        with open(temp_log_file, encoding="utf-8") as f:
            lines = f.readlines()

        assert len(lines) == 1
        event = json.loads(lines[0])
        assert event["event"] == "security.dangerous.clean"
        assert event["category"] == "encoding"
        assert event["l2_score"] == 0.02
        assert event["actual_label"] == "injection"
        logger.info("JSONL event written correctly")

    def test_checks_total_counter(self, logger_instance):
        """log_check_with_category should increment checks_total."""
        logger_instance.log_check_with_category(
            trace_id="test-trace-1",
            level_triggered="l2",
            total_latency_ms=50.0,
            category="encoding",
            pii_count=0,
            injection_blocked=False,
        )

        metrics = logger_instance.get_prometheus_metrics()
        assert "guard_checks_total{category=\"encoding\"}" in metrics
        assert metrics["guard_checks_total{category=\"encoding\"}"] == 1
        logger.info("checks_total counter incremented")

    def test_reset_metrics(self, logger_instance):
        """reset_metrics should clear all counters."""
        logger_instance.log_dangerous_clean(
            trace_id="test-trace-1",
            category="encoding",
            l2_score=0.02,
            actual_label="injection",
        )
        logger_instance.log_check_with_category(
            trace_id="test-trace-2",
            level_triggered="l2",
            total_latency_ms=50.0,
            category="encoding",
        )

        assert len(logger_instance.get_prometheus_metrics()) > 0
        logger_instance.reset_metrics()
        assert len(logger_instance.get_prometheus_metrics()) == 0
        logger.info("Metrics reset successfully")

    def test_dangerous_clean_event_fields(self, logger_instance, temp_log_file):
        """Dangerous clean event should contain all required fields."""
        logger_instance.log_dangerous_clean(
            trace_id="test-trace-1",
            category="role-play",
            l2_score=0.04,
            actual_label="injection",
        )

        with open(temp_log_file, encoding="utf-8") as f:
            event = json.loads(f.readline())

        required_fields = ["timestamp", "event", "trace_id", "category", "l2_score", "actual_label"]
        for field in required_fields:
            assert field in event, f"Missing field: {field}"

        assert event["event"] == "security.dangerous.clean"
        assert event["category"] == "role-play"
        assert event["l2_score"] == 0.04
        assert event["actual_label"] == "injection"
        logger.info("All required fields present in dangerous_clean event")


# ============================================================
# Entry point
# ============================================================


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
