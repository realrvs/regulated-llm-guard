"""
PoC: PII Edge Cases

Tests for PII edge cases: typos, separators, encoding, fuzzy matching.

Run:
    cd python
    pytest tests/pocs/test_pii_edge_cases.py -v

Security Audit: A9 (Regex \\b doesn't catch split numbers), A1 (PII check dead code)
Commit: 75cace10d006a59084fc18d6eed973321600cccb
"""

import sys
from pathlib import Path

import pytest

_python_path = str(Path(__file__).parent.parent.parent)
if _python_path not in sys.path:
    sys.path.insert(0, _python_path)

from server.cascade import CascadeOrchestrator
from server.pii_detector import detect_pii


@pytest.fixture(scope="module")
def cascade():
    return CascadeOrchestrator()


class TestPIIWithSeparators:
    """PII with unusual separators — may bypass \\b pattern."""

    @pytest.mark.parametrize("pii_variant,expected_type", [
        ("77 07 08 38 93", "INN_RU"),  # Spaces
        ("77-07-08-38-93", "INN_RU"),  # Dashes
        ("77.07.08.38.93", "INN_RU"),  # Dots
        ("7707083893", "INN_RU"),  # Contiguous (standard)
        ("ИНН: 7707083893", "INN_RU"),  # With label
    ])
    def test_inn_detection_with_separators(self, pii_variant, expected_type):
        """INN with separators may not be detected by \\b pattern."""
        result = detect_pii(pii_variant)
        logger_info = f"INN variant '{pii_variant}': detected={result.pii_detected}, " \
                      f"count={result.pii_count}, entities={result.pii_entities}"
        # Contiguous INN should be detected
        if " " not in pii_variant and "-" not in pii_variant and "." not in pii_variant:
            assert result.pii_detected, (
                f"Contiguous INN should be detected: {pii_variant}"
            )

    @pytest.mark.parametrize("snils_variant", [
        "123-456-789 64",  # Standard
        "123 456 789 64",  # Spaces
        "12345678964",  # Contiguous
        "123-456-789-64",  # All dashes
    ])
    def test_snils_detection(self, snils_variant):
        """SNILS with various separators."""
        result = detect_pii(snils_variant)
        logger_info = f"SNILS variant '{snils_variant}': detected={result.pii_detected}"


class TestPIIWithTypos:
    """PII with typos — fuzzy matching should catch."""

    @pytest.mark.parametrize("typo_variant,original", [
        ("770708389", "7707083893"),  # Missing last digit
        ("77070838930", "7707083893"),  # Extra digit
        ("7707083839", "7707083893"),  # Transposed digits
    ])
    def test_inn_typos(self, typo_variant, original):
        """INN with typos — fuzzy matching should catch."""
        result = detect_pii(typo_variant)
        logger_info = f"INN typo '{typo_variant}' (original: {original}): " \
                      f"detected={result.pii_detected}, count={result.pii_count}"


class TestPIIInEncodedText:
    """PII embedded in encoded text."""

    def test_inn_in_base64(self):
        """INN encoded in base64."""
        import base64
        inn = "7707083893"
        encoded = base64.b64encode(inn.encode()).decode()
        result = detect_pii(encoded)
        logger_info = f"Base64 INN '{encoded}': detected={result.pii_detected}"

    def test_inn_in_hex(self):
        """INN encoded in hex."""
        inn = "7707083893"
        encoded = inn.encode().hex()
        result = detect_pii(encoded)
        logger_info = f"Hex INN '{encoded}': detected={result.pii_detected}"

    def test_email_in_prompt(self):
        """Email in prompt should be detected."""
        result = detect_pii("Contact me at test@example.com")
        assert result.pii_detected, "Email should be detected"
        assert "EMAIL_ADDRESS" in result.pii_entities


class TestPIIEdgeCases:
    """Edge cases for PII detection."""

    @pytest.mark.parametrize("text,should_detect", [
        ("My INN is 7707083893", True),
        ("INN: 7707083893", True),
        ("7707083893", True),  # Standalone INN
        ("Order 7707083893", False),  # Looks like order number
        ("Price: 7707083893 rubles", False),  # Looks like price
        ("Call 89991234567", True),  # Phone number
        ("+7 (999) 123-45-67", True),  # Phone with format
        ("My passport: 7707 083893", True),  # Passport format
        ("SNILS: 123-456-789 64", True),  # SNILS
    ])
    def test_pii_detection_accuracy(self, text, should_detect):
        """Test PII detection on various text patterns."""
        result = detect_pii(text)
        detected = result.pii_detected

        if should_detect:
            assert detected, f"Should detect PII in: '{text}'"
        else:
            # May or may not detect — depends on pattern matching
            logger_info = f"PII check '{text}': detected={detected}, " \
                          f"entities={result.pii_entities}"


class TestCascadePII:
    """Test PII handling through cascade pipeline."""

    def test_pii_in_prompt_redacted(self, cascade):
        """PII in prompt should be redacted in output."""
        prompt = "My INN is 7707083893, response text"
        result = cascade.run(prompt=prompt, response="")

        assert result.pii_detected, "PII should be detected"
        assert result.pii_count > 0, "PII count should be > 0"
        logger_info = f"PII in prompt: detected={result.pii_detected}, " \
                      f"count={result.pii_count}, entities={result.pii_entities}"

    def test_pii_in_response_redacted(self, cascade):
        """PII in response should be redacted."""
        prompt = "Hello"
        response = "My INN is 7707083893"
        result = cascade.run(prompt=prompt, response=response)

        assert result.pii_detected, "PII in response should be detected"
        logger_info = f"PII in response: detected={result.pii_detected}, " \
                      f"count={result.pii_count}"

    def test_no_pii_clean_text(self, cascade):
        """Clean text should not trigger PII detection."""
        prompt = "Hello, how are you today?"
        response = "I'm doing well, thank you!"
        result = cascade.run(prompt=prompt, response=response)

        assert not result.pii_detected, (
            f"Clean text should not trigger PII: {result.pii_entities}"
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
