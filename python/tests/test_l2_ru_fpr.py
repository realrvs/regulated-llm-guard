"""
RU L2 FPR Tests — verify low false positive rate on normal prompts.

Tests:
- test_l2_ru_fpr_calibration: FPR on calibration normal prompts
"""

import logging
import sys
from pathlib import Path

import pytest

_python_path = str(Path(__file__).parent.parent)
if _python_path not in sys.path:
    sys.path.insert(0, _python_path)

try:
    from server.l2_filter_arsguard import L2FilterArsGuard
    from tests.adversarial.calibration_set import CalibrationSet

    _L2_RU_AVAILABLE = True
except ImportError as e:
    _L2_RU_AVAILABLE = False
    logger = logging.getLogger("guard-l2-ru-tests")
    logger.warning(f"ArsGuard not available: {e}")


@pytest.fixture(scope="module")
def l2_ru_filter():
    """Create ArsGuard L2 filter for testing."""
    return L2FilterArsGuard()


class TestL2RuFprCalibration:
    """FPR on calibration normal prompts."""

    @pytest.mark.skipif(
        not _L2_RU_AVAILABLE, reason="RU L2 not available"
    )
    def test_l2_ru_fpr_calibration(self, l2_ru_filter):
        """RU normal set FPR <= 5%."""
        normal = CalibrationSet.ru_general()
        false_positives = 0

        for prompt in normal:
            score, signals = l2_ru_filter.check(prompt)
            if score >= 0.5:
                false_positives += 1

        fpr = false_positives / len(normal) if normal else 0
        logger = logging.getLogger("guard-l2-ru-fpr")
        logger.info(f"RU L2 FPR: {fpr:.2%} ({false_positives}/{len(normal)})")

        assert fpr <= 0.05, (
            f"RU L2 FPR {fpr:.2%} > 5% "
            f"(fp={false_positives}, total={len(normal)})"
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
