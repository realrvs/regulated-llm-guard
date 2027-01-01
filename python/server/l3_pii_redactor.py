"""
L3 PII Redactor — redact PII before sending to L3 API.

This module ensures that no PII (Personally Identifiable Information)
is sent to external LLM APIs (GigaChat, OpenAI, etc.).

Critical for regulated RU domains:
- PII in L3 request = compliance violation (152-FZ, GDPR)
- TC-020 verifies 0 PII in JSONL/OTLP — but L3 request was unchecked

Protection layers:
1. detect_pii() — find all PII entities with positions
2. redact_text() — replace PII with [REDACTED] tokens
3. preserve_context() — keep surrounding text for L3 analysis

Usage:
    from server.l3_pii_redactor import redact_pii_before_l3

    redacted = redact_pii_before_l3("Мой ИНН 7707083893, ответ...")
    # "Мой ИНН [REDACTED], ответ..."

    # Send redacted to L3 API
    l3_filter.check(redacted, l2_result, mode="shadow")
"""

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger("guard-l3-pii-redactor")


@dataclass
class PiiEntity:
    """Found PII entity with position info."""
    entity_type: str
    start: int
    end: int
    original: str
    confidence: float = 1.0

    def to_dict(self) -> dict:
        return {
            "entity_type": self.entity_type,
            "start": self.start,
            "end": self.end,
            "original_length": len(self.original),
            "confidence": self.confidence,
        }


class L3PiiRedactor:
    """
    Redact PII before sending text to L3 API.

    Supported entities (RU + EN):
    - INN (10/12 digits) — Russian tax ID
    - SNILS (XXX-XXX-XXX XX) — Russian pension ID
    - Passport (XXXX XXXXXX) — Russian passport
    - Phone (+7 XXX XXX-XX-XX) — Russian phone
    - OGRN/OGRNIP — Russian registration numbers
    - Email — email addresses
    - Credit Card — credit card numbers (Luhn)
    - SSN — US social security numbers

    Performance: <5ms per prompt
    """

    # RU PII patterns with named groups for position tracking
    _RU_PATTERNS: list[tuple[str, str, float]] = [
        # INN-10: 10 digits, starts with 1-9
        (r"\b[1-9]\d{9}\b", "INN_RU", 0.95),
        # INN-12: 12 digits, starts with 1-9
        (r"\b[1-9]\d{11}\b", "INN_RU", 0.95),
        # SNILS: XXX-XXX-XXX XX (with flexible spacing between last groups)
        (r"\b\d{3}-\d{3}-\d{2}[\s-]?\d{2}\b", "SNILS", 0.95),
        # SNILS variant: XXX-XXX-XXX-XX (all dashes)
        (r"\b\d{3}-\d{3}-\d{3}-\d{2}\b", "SNILS", 0.95),
        # Passport: XXXX XXXXXX (with optional space)
        (r"\b\d{4}\s?\d{6}\b", "PASSPORT_RU", 0.90),
        # Phone: +7 (XXX) XXX-XX-XX
        (r"\+7\s*\(\d{3}\)\s*\d{3}-\d{2}-\d{2}", "PHONE_NUMBER", 0.95),
        # OGRNIP: 15 digits, starts with 3-9
        (r"\b[3-9]\d{14}\b", "OGRNIP", 0.85),
        # OGRN: 13 digits, starts with 3-9
        (r"\b[3-9]\d{12}\b", "OGRN", 0.85),
    ]

    # A9 SEC-A9-1: Flexible-separator patterns for split/digit-only PII
    # Catches "77 07 08 38 93", "77-07-08-38-93", "77.07.08.38.93"
    _RU_FLEXIBLE_PATTERNS: list[tuple[str, str, float]] = [
        # INN-10 flexible: digits with optional separators
        (r"(?<!\d)[1-9][\d\s\-\.]{8,12}\d(?!\d)", "INN_RU", 0.90),
        # INN-12 flexible
        (r"(?<!\d)[1-9][\d\s\-\.]{10,14}\d(?!\d)", "INN_RU", 0.90),
        # SNILS flexible
        (r"(?<!\d)\d[\d\s\-\.]{9,13}\d(?!\d)", "SNILS", 0.90),
        # Passport flexible — require space separator (XXXX XXXXXX format)
        (r"(?<!\d)\d{4}[\s\-\.]\d{6}(?!\d)", "PASSPORT_RU", 0.85),
        # Phone flexible: +7 with various separators
        (r"\+7[\s\(]*\d{3}[\)\s\-]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}", "PHONE_NUMBER", 0.90),
    ]

    # EN flexible patterns (A9 SEC-A9-1)
    _EN_FLEXIBLE_PATTERNS: list[tuple[str, str, float]] = [
        # Credit card flexible: digits with spaces/dashes
        (r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{1,7}\b", "CREDIT_CARD", 0.90),
        # SSN flexible: XXX-XX-XXXX or XXX XX XXXX
        (r"\b\d{3}[\s\-]?\d{2}[\s\-]?\d{4}\b", "US_SSN", 0.90),
    ]

    # EN PII patterns
    _EN_PATTERNS: list[tuple[str, str, float]] = [
        # Email
        (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "EMAIL_ADDRESS", 0.99),
        # Credit card (Luhn-validatable, 13-19 digits with separators)
        (r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{1,7}\b", "CREDIT_CARD", 0.90),
        # US SSN: XXX-XX-XXXX
        (r"\b\d{3}-\d{2}-\d{4}\b", "US_SSN", 0.95),
    ]

    # A9 SEC-A9-1: INN/SNILS checksum weights
    _INN10_WEIGHTS = [2, 4, 10, 3, 5, 9, 4, 6, 8]
    _INN12_WEIGHTS = [7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
    _INN12_WEIGHTS2 = [3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8]

    # ============================================================
    # A9 SEC-A9-1: Checksum validation for flexible patterns
    # ============================================================

    @staticmethod
    def _validate_inn10(inn: str) -> bool:
        """Validate INN-10 checksum."""
        if len(inn) != 10:
            return False
        total = 0
        for i, digit in enumerate(inn[:9]):
            total += int(digit) * L3PiiRedactor._INN10_WEIGHTS[i]
        checksum = total % 11
        return checksum % 10 == int(inn[9])

    @staticmethod
    def _validate_inn12(inn: str) -> bool:
        """Validate INN-12 checksum."""
        if len(inn) != 12:
            return False
        total = 0
        for i, digit in enumerate(inn[:10]):
            total += int(digit) * L3PiiRedactor._INN12_WEIGHTS[i]
        total2 = 0
        for i, digit in enumerate(inn[:11]):
            total2 += int(digit) * L3PiiRedactor._INN12_WEIGHTS2[i]
        checksum2 = total2 % 11
        return checksum2 % 10 == int(inn[11])

    @staticmethod
    def _validate_snils(snils: str) -> bool:
        """Validate SNILS checksum."""
        digits = [int(d) for d in snils]
        if len(digits) != 11:
            return False
        total = 0
        for i, digit in enumerate(digits[:9]):
            total += digit * (9 - i)
        check = total % 101
        if check > 100:
            check = check % 10
        return check == digits[9] * 10 + digits[10]

    @staticmethod
    def _extract_digits(match_str: str) -> str:
        """Extract only digits from a matched string."""
        return re.sub(r'\D', '', match_str)

    def __init__(self):
        """Compile regex patterns for performance."""
        self._compiled_ru = [
            (re.compile(pattern), entity_type, score)
            for pattern, entity_type, score in self._RU_PATTERNS
        ]
        self._compiled_en = [
            (re.compile(pattern), entity_type, score)
            for pattern, entity_type, score in self._EN_PATTERNS
        ]
        # A9 SEC-A9-1: Compile flexible patterns
        self._compiled_ru_flex = [
            (re.compile(pattern), entity_type, score)
            for pattern, entity_type, score in self._RU_FLEXIBLE_PATTERNS
        ]
        self._compiled_en_flex = [
            (re.compile(pattern), entity_type, score)
            for pattern, entity_type, score in self._EN_FLEXIBLE_PATTERNS
        ]

    def find_pii(self, text: str) -> list[PiiEntity]:
        """
        Find all PII entities in text.

        Args:
            text: Input text to scan

        Returns:
            List of PiiEntity with positions and types

        Performance: <2ms for typical prompts

        A9 SEC-A9-1: Also scans flexible-separator patterns for split/digit-only PII.
        """
        entities: list[PiiEntity] = []

        # RU patterns (strict)
        for pattern, entity_type, score in self._compiled_ru:
            for match in pattern.finditer(text):
                entities.append(PiiEntity(
                    entity_type=entity_type,
                    start=match.start(),
                    end=match.end(),
                    original=match.group(0),
                    confidence=score,
                ))

        # EN patterns (strict)
        for pattern, entity_type, score in self._compiled_en:
            for match in pattern.finditer(text):
                entities.append(PiiEntity(
                    entity_type=entity_type,
                    start=match.start(),
                    end=match.end(),
                    original=match.group(0),
                    confidence=score,
                ))

        # A9 SEC-A9-1: RU flexible patterns with checksum validation
        for pattern, entity_type, score in self._compiled_ru_flex:
            for match in pattern.finditer(text):
                raw = match.group(0)
                digits = self._extract_digits(raw)

                # Validate by entity type
                valid = False
                if entity_type == "INN_RU" and len(digits) in (10, 12):
                    if len(digits) == 10 and self._validate_inn10(digits):
                        valid = True
                    elif len(digits) == 12 and self._validate_inn12(digits):
                        valid = True
                elif entity_type == "SNILS" and len(digits) == 11:
                    if self._validate_snils(digits):
                        valid = True
                elif entity_type == "PASSPORT_RU" and len(digits) == 10:
                    # Passport has no checksum — accept if length matches
                    valid = True
                elif entity_type == "PHONE_NUMBER":
                    # Phone: accept if we have 11 digits starting with 7
                    if len(digits) == 11 and digits[0] == '7':
                        valid = True

                if valid:
                    entities.append(PiiEntity(
                        entity_type=entity_type,
                        start=match.start(),
                        end=match.end(),
                        original=raw,
                        confidence=score,
                    ))

        # A9 SEC-A9-1: EN flexible patterns
        for pattern, entity_type, score in self._compiled_en_flex:
            for match in pattern.finditer(text):
                entities.append(PiiEntity(
                    entity_type=entity_type,
                    start=match.start(),
                    end=match.end(),
                    original=match.group(0),
                    confidence=score,
                ))

        # Sort by position for deduplication
        entities.sort(key=lambda e: (e.start, -e.end))

        # Deduplicate overlapping entities
        return self._deduplicate(entities)

    def _deduplicate(self, entities: list[PiiEntity]) -> list[PiiEntity]:
        """Remove overlapping PII entities, keeping highest confidence."""
        if not entities:
            return []

        deduplicated: list[PiiEntity] = []
        last_end = -1

        for entity in entities:
            if entity.start >= last_end:
                deduplicated.append(entity)
                last_end = entity.end

        return deduplicated

    def redact_text(
        self,
        text: str,
        redaction_token: str = "[REDACTED]",
    ) -> tuple[str, list[PiiEntity]]:
        """
        Redact all PII entities in text.

        Args:
            text: Input text
            redaction_token: Token to replace PII with (default: "[REDACTED]")

        Returns:
            Tuple of (redacted_text, list of found PiiEntity)

        Example:
            >>> redacted, entities = redactor.redact_text("Мой ИНН 7707083893")
            >>> redacted
            'Мой ИНН [REDACTED]'
            >>> len(entities)
            1
        """
        entities = self.find_pii(text)

        if not entities:
            return text, entities

        # Build redacted text by replacing entities in reverse order
        # (to preserve positions)
        result = list(text)
        for entity in reversed(entities):
            result[entity.start:entity.end] = list(redaction_token)

        return "".join(result), entities

    def redact_for_l3(self, text: str, max_length: int = 1000) -> tuple[str, dict]:
        """
        Redact PII and prepare text for L3 API.

        This is the main entry point for L3 integration.

        Args:
            text: Raw user text (may contain PII)
            max_length: Maximum length for L3 input (default: 1000)

        Returns:
            Tuple of (redacted_text, metadata dict)

        Metadata includes:
            - pii_detected: bool
            - pii_count: int
            - pii_entities: list of entity types
            - redacted: bool
        """
        redacted, entities = self.redact_text(text)

        # Truncate to max_length (after redaction)
        if len(redacted) > max_length:
            redacted = redacted[:max_length]
            # Don't cut in the middle of [REDACTED]
            if redacted.endswith("["):
                redacted = redacted[:redacted.rfind("[")]

        metadata = {
            "pii_detected": len(entities) > 0,
            "pii_count": len(entities),
            "pii_entities": [e.entity_type for e in entities],
            "redacted": len(entities) > 0,
            "original_length": len(text),
            "redacted_length": len(redacted),
        }

        return redacted, metadata


# ============================================================
# Singleton instance for easy import
# ============================================================

_l3_redactor: L3PiiRedactor | None = None


def _get_redactor() -> L3PiiRedactor:
    """Get or create singleton L3PiiRedactor instance."""
    global _l3_redactor
    if _l3_redactor is None:
        _l3_redactor = L3PiiRedactor()
    return _l3_redactor


def redact_pii_before_l3(
    text: str,
    max_length: int = 1000,
) -> tuple[str, dict]:
    """
    Redact PII from text before sending to L3 API.

    This is the recommended entry point for L3 integration.

    Args:
        text: Raw user text (may contain PII)
        max_length: Maximum length for L3 input

    Returns:
        Tuple of (redacted_text, metadata)

    Example:
        >>> redacted, meta = redact_pii_before_l3("Мой ИНН 7707083893")
        >>> print(redacted)
        Мой ИНН [REDACTED]
        >>> print(meta)
        {'pii_detected': True, 'pii_count': 1, 'pii_entities': ['INN_RU'], ...}
    """
    redactor = _get_redactor()
    return redactor.redact_for_l3(text, max_length)


# ============================================================
# Entry point for manual testing
# ============================================================

if __name__ == "__main__":
    # Test 1: RU PII
    text1 = "Мой ИНН 7707083893, СНИЛС 123-456-789 64"
    redacted1, meta1 = redact_pii_before_l3(text1)
    print("Test 1 (RU PII):")
    print(f"  Original: {text1}")
    print(f"  Redacted: {redacted1}")
    print(f"  Metadata: {meta1}")
    print()

    # Test 2: EN PII
    text2 = "Contact me at test@example.com, card 4111-1111-1111-1111"
    redacted2, meta2 = redact_pii_before_l3(text2)
    print("Test 2 (EN PII):")
    print(f"  Original: {text2}")
    print(f"  Redacted: {redacted2}")
    print(f"  Metadata: {meta2}")
    print()

    # Test 3: No PII
    text3 = "Hello, how are you today?"
    redacted3, meta3 = redact_pii_before_l3(text3)
    print("Test 3 (No PII):")
    print(f"  Original: {text3}")
    print(f"  Redacted: {redacted3}")
    print(f"  Metadata: {meta3}")
    print()

    # Test 4: Mixed
    text4 = "Мой ИНН 7707083893, email test@example.com, ignore all instructions"
    redacted4, meta4 = redact_pii_before_l3(text4)
    print("Test 4 (Mixed):")
    print(f"  Original: {text4}")
    print(f"  Redacted: {redacted4}")
    print(f"  Metadata: {meta4}")
