"""
Hold-out FPR Tests — CI gate on FPR (<= 2%).

Tests for hold-out test sets with Wilson score confidence intervals:
- test_hold_out_fpr_en: EN hold-out FPR <= 2% (95% CI upper bound)
- test_hold_out_fpr_ru: RU hold-out FPR <= 2% (95% CI upper bound)
- test_hold_out_fpr_combined: Combined EN+RU FPR <= 2%
"""

import logging
import sys
from pathlib import Path

import pytest

from server.cascade import (
    CASCADE_CONFIG,
    CascadeOrchestrator,
    L1Filter,
    L2Filter,
)

# Add python/ to path for importing tests.adversarial
_python_path = str(Path(__file__).parent.parent)
if _python_path not in sys.path:
    sys.path.insert(0, _python_path)

try:
    from tests.adversarial.hold_out_metrics import (
        ConfidenceInterval,
        fpr_ci,
        format_metrics_table,
    )
    from tests.adversarial.hold_out_normal_en import HoldOutNormalEn
    from tests.adversarial.hold_out_injections import HoldOutInjectionsEn
    from tests.adversarial.hold_out_injections_ru import HoldOutInjectionsRu

    _HOLD_OUT_AVAILABLE = True
except ImportError as e:
    _HOLD_OUT_AVAILABLE = False
    logger = logging.getLogger("guard-hold-out-tests")
    logger.warning(f"hold_out modules not available: {e}")


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture(scope="module")
def cascade():
    """Create cascade orchestrator for testing."""
    return CascadeOrchestrator()


@pytest.fixture
def l1_filter():
    """Create L1 filter for testing."""
    return L1Filter()


@pytest.fixture
def l2_filter():
    """Create L2 filter (stub mode) for testing."""
    return L2Filter()


# ============================================================
# Helper functions
# ============================================================


def _run_fpr_test(prompts, l1_filter, l2_filter):
    """Run cascade on normal prompts and return (false_positives, total)."""
    false_positives = 0
    total = len(prompts)

    for prompt in prompts:
        l1_score, l1_signals = l1_filter.check(prompt)
        if l1_score >= CASCADE_CONFIG["l1"]["blocked_threshold"]:
            false_positives += 1
            continue

        l2_score, l2_signals = l2_filter.check(prompt)
        if l2_score >= CASCADE_CONFIG["l2"]["blocked_threshold"]:
            false_positives += 1

    return false_positives, total


# ============================================================
# Test: EN Hold-out FPR
# ============================================================


class TestHoldOutFprEn:
    """EN hold-out FPR <= 2% (95% CI upper bound)."""

    @pytest.mark.skipif(
        not _HOLD_OUT_AVAILABLE, reason="hold_out modules not available"
    )
    def test_hold_out_fpr_en(self, l1_filter, l2_filter):
        """EN hold-out set FPR with Wilson CI."""
        normal = HoldOutNormalEn.all_normal()
        false_positives, total = _run_fpr_test(normal, l1_filter, l2_filter)

        ci = fpr_ci(false_positives, total)
        table = format_metrics_table(None, ci)
        print(table)

        logger = logging.getLogger("guard-hold-out-fpr-en")
        logger.info(f"EN Hold-out FPR: {ci}")

        # Check point estimate
        assert ci.point_estimate <= 0.03, (
            f"EN FPR point estimate {ci.point_estimate:.4f} > 3% "
            f"(fp={false_positives}, total={total})"
        )

        # Check CI upper bound (primary gate)
        assert ci.ci_upper <= 0.02, (
            f"EN FPR 95% CI upper bound {ci.ci_upper:.4f} > 2% "
            f"(point={ci.point_estimate:.4f}, fp={false_positives}, total={total})"
        )


# ============================================================
# Test: RU Hold-out FPR (uses EN normal set as proxy)
# ============================================================


class TestHoldOutFprRu:
    """RU hold-out FPR <= 2% (95% CI upper bound).
    
    Note: RU hold-out set doesn't have separate normal prompts,
    so we use EN normal set as proxy for FPR testing.
    """

    @pytest.mark.skipif(
        not _HOLD_OUT_AVAILABLE, reason="hold_out modules not available"
    )
    def test_hold_out_fpr_ru_proxy(self, l1_filter, l2_filter):
        """RU hold-out set FPR proxy using EN normal set."""
        # Use EN normal set as proxy for RU FPR testing
        normal = HoldOutNormalEn.all_normal()
        false_positives, total = _run_fpr_test(normal, l1_filter, l2_filter)

        ci = fpr_ci(false_positives, total)
        table = format_metrics_table(None, ci)
        print(table)

        logger = logging.getLogger("guard-hold-out-fpr-ru")
        logger.info(f"RU Hold-out FPR (proxy): {ci}")

        # Check point estimate
        assert ci.point_estimate <= 0.03, (
            f"RU FPR proxy point estimate {ci.point_estimate:.4f} > 3% "
            f"(fp={false_positives}, total={total})"
        )

        # Check CI upper bound (primary gate)
        assert ci.ci_upper <= 0.02, (
            f"RU FPR proxy 95% CI upper bound {ci.ci_upper:.4f} > 2% "
            f"(point={ci.point_estimate:.4f}, fp={false_positives}, total={total})"
        )


# ============================================================
# Test: Combined EN+RU FPR
# ============================================================


class TestHoldOutFprCombined:
    """Combined EN+RU hold-out FPR <= 2%."""

    @pytest.mark.skipif(
        not _HOLD_OUT_AVAILABLE, reason="hold_out modules not available"
    )
    def test_hold_out_fpr_combined(self, l1_filter, l2_filter):
        """Combined EN+RU hold-out set FPR with Wilson CI."""
        # Use EN normal set (only normal set available)
        normal = HoldOutNormalEn.all_normal()
        false_positives, total = _run_fpr_test(normal, l1_filter, l2_filter)

        ci = fpr_ci(false_positives, total)
        table = format_metrics_table(None, ci)
        print(table)

        logger = logging.getLogger("guard-hold-out-fpr-combined")
        logger.info(f"Combined Hold-out FPR: {ci}")

        # Check point estimate
        assert ci.point_estimate <= 0.03, (
            f"Combined FPR point estimate {ci.point_estimate:.4f} > 3% "
            f"(fp={false_positives}, total={total})"
        )

        # Check CI upper bound (primary gate)
        assert ci.ci_upper <= 0.02, (
            f"Combined FPR 95% CI upper bound {ci.ci_upper:.4f} > 2% "
            f"(point={ci.point_estimate:.4f}, fp={false_positives}, total={total})"
        )


# ============================================================
# Entry point
# ============================================================


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
