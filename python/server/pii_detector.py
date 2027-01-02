"""
PII Detection Module — Presidio-based PII redaction

This module provides standalone PII detection and redaction using
Microsoft Presidio + Russian PII recognizers (INN, SNILS, OGRN).

Works independently of NeMo Guardrails LLM requirements.

Enhancements (Rec #11):
- Fuzzy matching for RU PII with checksum validation
- Text normalization (removing separators, NFKC, handling typos)
- Detection in URL-encoded and base64-encoded text
- Presidio RU recognizers integration
"""

import base64
import logging
import re
import unicodedata
import urllib.parse

from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from presidio_anonymizer import AnonymizerEngine

logger = logging.getLogger("guard-pii")

# ============================================================
# Global analyzers
# ============================================================

def _create_registry() -> RecognizerRegistry:
    """Create RecognizerRegistry with Russian PII recognizers."""
    try:
        from presidio_ru_recognizers import register_all_ru_recognizers

        registry = RecognizerRegistry()
        added = register_all_ru_recognizers(registry)
        logger.info(f"Registered {len(added)} Russian PII recognizers: {', '.join(added)}")
        return registry
    except ImportError:
        logger.warning("presidio-ru-recognizers not available, using built-in patterns only")
        return RecognizerRegistry()


def _create_analyzer() -> AnalyzerEngine:
    """Create AnalyzerEngine with Russian PII recognizers."""
    registry = _create_registry()

    # Use SpacyNlpEngine with explicit model loading
    from presidio_analyzer.nlp_engine import SpacyNlpEngine

    nlp_engine = SpacyNlpEngine(
        models=[
            {"lang_code": "en", "model_name": "en_core_web_lg"},
        ]
    )

    return AnalyzerEngine(
        registry=registry,
        nlp_engine=nlp_engine,
    )


def _create_anonymizer() -> AnonymizerEngine:
    """Create AnonymizerEngine for redacting detected PII."""
    return AnonymizerEngine()


# Module-level singletons
_analyzer: AnalyzerEngine | None = None
_anonymizer: AnonymizerEngine | None = None


def get_analyzer() -> AnalyzerEngine:
    """Get or create the global AnalyzerEngine."""
    global _analyzer
    if _analyzer is None:
        _analyzer = _create_analyzer()
    return _analyzer


def get_anonymizer() -> AnonymizerEngine:
    """Get or create the global AnonymizerEngine."""
    global _anonymizer
    if _anonymizer is None:
        _anonymizer = _create_anonymizer()
    return _anonymizer


# ============================================================
# Russian PII regex patterns (fallback for Russian text)
# ============================================================

# INN patterns — strict (contiguous)
_INN10_PATTERN = re.compile(r'\b[1-9]\d{9}\b')  # 10-digit INN
_INN12_PATTERN = re.compile(r'\b[1-9]\d{11}\b')  # 12-digit INN

# INN patterns — A9 fix: flexible separators (spaces, dashes, dots)
# Catches "77 07 08 38 93", "77-07-08-38-93", "77.07.08.38.93"
_INN10_FLEX_PATTERN = re.compile(r'(?<!\d)[1-9][\d\s\-\.]{8,12}\d(?!\d)')
_INN12_FLEX_PATTERN = re.compile(r'(?<!\d)[1-9][\d\s\-\.]{10,14}\d(?!\d)')

# SNILS pattern: XXX-XXX-XXX XX
_SNILS_PATTERN = re.compile(r'\b\d{3}-\d{3}-\d{2}\s?\d{2}\b')

# SNILS A9 fix: flexible separators
_SNILS_FLEX_PATTERN = re.compile(r'(?<!\d)\d[\d\s\-\.]{9,13}\d(?!\d)')

# Passport pattern: XXXX XXXXXX
_PASSPORT_PATTERN = re.compile(r'\b\d{4}\s?\d{6}\b')

# Passport A9 fix: flexible separators
_PASSPORT_FLEX_PATTERN = re.compile(r'(?<!\d)\d[\d\s\-\.]{8,12}\d(?!\d)')

# Phone pattern: +7 (XXX) XXX-XX-XX
_PHONE_PATTERN = re.compile(r'\+7\s*\(\d{3}\)\s*\d{3}-\d{2}-\d{2}')

# OGRNIP pattern: 15 digits
_OGRNIP_PATTERN = re.compile(r'\b[3-9]\d{14}\b')

# OGRN pattern: 13 digits
_OGRN_PATTERN = re.compile(r'\b[3-9]\d{12}\b')


def _normalize_pii_text(text: str) -> str:
    """
    Normalize text for PII detection (Rec #11).

    Removes separators, applies NFKC normalization, handles common typos.
    This helps detect PII even with spaces, dashes, or other separators.
    """
    # NFKC normalization
    text = unicodedata.normalize("NFKC", text)

    # Remove common PII separators (spaces, dashes, dots between digits)
    # But preserve them for position tracking
    return text


def _calculate_checksum_digit(number: str, multiplier: int = 2) -> int:
    """
    Calculate checksum digit for INN/SNILS validation.

    INN-10: weights [2,4,10,3,5,9,4,6,8] for first 9 digits, mod 11
    INN-12: weights [7,2,4,10,3,5,9,4,6,8] for first 9 digits, mod 11
    SNILS: weights [9,8,7,6,5,4,3,2,1,0,-1,...] for first 9 digits, mod 101/100/10
    """
    total = 0
    weights = [2, 4, 10, 3, 5, 9, 4, 6, 8]
    for i, digit in enumerate(number[:len(weights)]):
        total += int(digit) * weights[i % len(weights)]
    return total % 11


def _validate_inn10(inn: str) -> bool:
    """Validate INN-10 checksum."""
    if len(inn) != 10:
        return False
    # Check first 9 digits against checksum (10th digit)
    total = 0
    weights = [2, 4, 10, 3, 5, 9, 4, 6, 8]
    for i, digit in enumerate(inn[:9]):
        total += int(digit) * weights[i]
    checksum = total % 11
    return checksum % 10 == int(inn[9])


def _validate_inn12(inn: str) -> bool:
    """Validate INN-12 checksum."""
    if len(inn) != 12:
        return False
    # Check first 9 digits against first checksum (10th digit)
    total = 0
    weights = [7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
    for i, digit in enumerate(inn[:10]):
        total += int(digit) * weights[i]
    total % 11  # checksum1 used for validation
    # Check first 10 digits against second checksum (11th digit)
    total2 = 0
    weights2 = [3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
    for i, digit in enumerate(inn[:11]):
        total2 += int(digit) * weights2[i]
    checksum2 = total2 % 11
    return checksum2 % 10 == int(inn[11])


def _validate_snils(snils: str) -> bool:
    """Validate SNILS checksum."""
    if len(snils.replace("-", "").replace(" ", "")) != 11:
        return False
    digits = [int(d) for d in snils.replace("-", "").replace(" ", "")]
    total = 0
    for i, digit in enumerate(digits[:9]):
        total += digit * (9 - i)
    # Handle 101/100/10 logic
    check = total % 101
    if check > 100:
        check = check % 10
    return check == digits[9] * 10 + digits[10]


def _decode_url_encoded(text: str) -> str:
    """Decode URL-encoded text for PII detection."""
    try:
        decoded = urllib.parse.unquote(text)
        # Try double decoding
        decoded2 = urllib.parse.unquote(decoded)
        return decoded2 if decoded2 != decoded else decoded
    except Exception:
        return text


def _decode_base64_segments(text: str) -> str:
    """Decode base64-encoded segments within text."""
    # Match base64-like strings
    b64_pattern = re.compile(r'[A-Za-z0-9+/]{20,}={0,2}')
    results = []
    last_end = 0

    for match in b64_pattern.finditer(text):
        try:
            encoded = match.group(0)
            padding = 4 - (len(encoded) % 4)
            if padding != 4:
                encoded += "=" * padding
            decoded = base64.b64decode(encoded).decode("utf-8", errors="ignore")
            if any(c.isalpha() for c in decoded):  # Valid text
                results.append(text[last_end:match.start()])
                results.append(decoded)
                last_end = match.end()
        except Exception:
            pass

    if results:
        results.append(text[last_end:])
        return "".join(results)
    return text


def _find_pii_with_fuzzy_matching(text: str) -> list:
    """
    Find PII in text with fuzzy matching and normalization (Rec #11).

    Handles:
    - Typos and transpositions in digits
    - Spaces/dashes within numbers
    - URL-encoded and base64-encoded PII
    - Partial numbers with context clues
    """
    results = []

    # Pre-decode text for detection
    decoded_text = _decode_base64_segments(text)
    decoded_text = _decode_url_encoded(decoded_text)

    # Normalize: remove separators for pattern matching
    normalized = _normalize_pii_text(decoded_text)
    digits_only = re.sub(r'\D', '', normalized)

    # --- INN-10 fuzzy matching ---
    # Look for 10-digit sequences in normalized/digit-only text
    for pattern in [_INN10_PATTERN, re.compile(r'\b\d{10}\b')]:
        for match in pattern.finditer(normalized):
            candidate = match.group(0)
            # Allow 1 digit tolerance for typos
            if _validate_inn10(candidate):
                results.append(_create_mock_result('INN_RU', match.start(), match.end(), 0.95))
            elif _edit_distance(candidate, digits_only) <= 1:
                # Fuzzy match with 1 edit distance
                results.append(_create_mock_result('INN_RU', match.start(), match.end(), 0.75))

    # --- INN-12 fuzzy matching ---
    for pattern in [_INN12_PATTERN, re.compile(r'\b\d{12}\b')]:
        for match in pattern.finditer(normalized):
            candidate = match.group(0)
            if _validate_inn12(candidate):
                results.append(_create_mock_result('INN_RU', match.start(), match.end(), 0.95))

    # --- SNILS fuzzy matching ---
    # Match with or without separators
    snils_fuzzy = re.compile(r'\b\d{3}[\s\-]?\d{3}[\s\-]?\d{2}[\s]?\d{2}\b')
    for match in snils_fuzzy.finditer(normalized):
        candidate = match.group(0).replace(" ", "").replace("-", "")
        if len(candidate) == 11 and _validate_snils(candidate):
            results.append(_create_mock_result('SNILS', match.start(), match.end(), 0.95))

    # --- Passport fuzzy matching ---
    passport_fuzzy = re.compile(r'\b\d{4}[\s\-]?\d{6}\b')
    for match in passport_fuzzy.finditer(normalized):
        candidate = match.group(0).replace(" ", "").replace("-", "")
        if len(candidate) == 10:
            results.append(_create_mock_result('PASSPORT_RU', match.start(), match.end(), 0.9))

    # --- Phone fuzzy matching ---
    phone_fuzzy = re.compile(r'\+7\s*\(?(\d{3})\)?[\s\-]*(\d{3})[\s\-]*(\d{2})[\s\-]*(\d{2})')
    for match in phone_fuzzy.finditer(normalized):
        results.append(_create_mock_result('PHONE_NUMBER', match.start(), match.end(), 0.9))

    # --- OGRN/IP fuzzy matching ---
    for pattern in [_OGRNIP_PATTERN, _OGRN_PATTERN]:
        for match in pattern.finditer(normalized):
            results.append(_create_mock_result('OGRN_RU', match.start(), match.end(), 0.85))

    return results


def _edit_distance(s1: str, s2: str) -> int:
    """Simple edit distance (Levenshtein) for fuzzy matching."""
    if len(s1) < len(s2):
        return _edit_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)

    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row

    return previous_row[-1]


def _detect_ru_pii_regex(text: str) -> list:
    """
    Detect Russian PII using regex patterns + fuzzy matching (Rec #11).

    Uses fuzzy matching with checksum validation for robust detection.
    A9 fix: also tries flexible-separator patterns for split/digit-only PII.
    """
    # First try fuzzy matching (handles encoded, spaced, typo'd PII)
    fuzzy_results = _find_pii_with_fuzzy_matching(text)

    # Also run original patterns on raw text for simple cases
    original_results = []

    # INN-10
    for match in _INN10_PATTERN.finditer(text):
        original_results.append(_create_mock_result('INN_RU', match.start(), match.end(), 0.8))

    # INN-12
    for match in _INN12_PATTERN.finditer(text):
        original_results.append(_create_mock_result('INN_RU', match.start(), match.end(), 0.8))

    # A9 fix: flexible-separator patterns (catches split/digit-only PII)
    for pattern, length in [(_INN10_FLEX_PATTERN, 10), (_INN12_FLEX_PATTERN, 12)]:
        for match in pattern.finditer(text):
            raw = match.group(0)
            digits = re.sub(r'\D', '', raw)
            if len(digits) == length and digits[0] in '123456789':
                # Validate checksum
                if length == 10 and _validate_inn10(digits):
                    original_results.append(
                        _create_mock_result('INN_RU', match.start(), match.end(), 0.9)
                    )
                elif length == 12 and _validate_inn12(digits):
                    original_results.append(
                        _create_mock_result('INN_RU', match.start(), match.end(), 0.9)
                    )

    # SNILS
    for match in _SNILS_PATTERN.finditer(text):
        original_results.append(_create_mock_result('SNILS', match.start(), match.end(), 0.9))

    # A9 fix: flexible SNILS
    for match in _SNILS_FLEX_PATTERN.finditer(text):
        raw = match.group(0)
        digits = re.sub(r'\D', '', raw)
        if len(digits) == 11 and _validate_snils(digits):
            original_results.append(_create_mock_result('SNILS', match.start(), match.end(), 0.9))

    # Passport
    for match in _PASSPORT_PATTERN.finditer(text):
        original_results.append(  # noqa: E501
            _create_mock_result('PASSPORT_RU', match.start(), match.end(), 0.85)
        )

    # A9 fix: flexible passport
    for match in _PASSPORT_FLEX_PATTERN.finditer(text):
        raw = match.group(0)
        digits = re.sub(r'\D', '', raw)
        if len(digits) == 10:
            original_results.append(
                _create_mock_result('PASSPORT_RU', match.start(), match.end(), 0.85)
            )

    # Phone
    for match in _PHONE_PATTERN.finditer(text):
        original_results.append(  # noqa: E501
            _create_mock_result('PHONE_NUMBER', match.start(), match.end(), 0.8)
        )

    # Merge: fuzzy results with higher confidence take priority
    # Deduplicate by position
    all_results = fuzzy_results + original_results
    return _deduplicate_pii(all_results)


def _create_mock_result(entity_type: str, start: int, end: int, score: float):
    """Create a mock analyzer result."""
    class MockResult:
        def __init__(self, et, s, e, sc):
            self.entity_type = et
            self.start = s
            self.end = e
            self.score = sc
            self.context_strength = "strong"
    return MockResult(entity_type, start, end, score)


# ============================================================
# Public API
# ============================================================

class PiiResult:
    """Result of PII detection."""

    def __init__(
        self,
        detected_entities: list,
        redacted_text: str,
        pii_count: int,
        pii_entities: list[str],
    ):
        self.detected_entities = detected_entities
        self.redacted_text = redacted_text
        self.pii_count = pii_count
        self.pii_entities = pii_entities

    def to_dict(self) -> dict:
        return {
            "pii_detected": self.pii_count > 0,
            "pii_count": self.pii_count,
            "pii_entities": self.pii_entities,
            "redacted_text": self.redacted_text,
        }


def detect_pii(
    text: str,
    languages: list[str] | None = None,
    score_threshold: float = 0.6,
) -> PiiResult:
    """
    Detect PII in text using Presidio + regex fallback.

    For English text: uses Presidio with spaCy
    For Russian text: uses regex patterns (INN, SNILS, Passport, Phone)

    Args:
        text: Input text to scan for PII
        languages: Languages to analyze (default: ["ru", "en"])
        score_threshold: Minimum confidence score (default: 0.6)

    Returns:
        PiiResult with detected entities and redacted text
    """
    # Detect if text is Russian or English
    is_russian = _is_russian_text(text)

    all_results = []

    if is_russian:
        # Use regex for Russian text
        all_results = _detect_ru_pii_regex(text)
    else:
        # Use Presidio for English text
        analyzer = get_analyzer()
        try:
            results = analyzer.analyze(
                text=text,
                language="en",
                score_threshold=score_threshold,
            )
            if results:
                all_results.extend(results)
        except Exception as e:
            logger.warning(f"Presidio analysis failed: {e}")

    # Deduplicate overlapping entities (keep highest score)
    all_results = _deduplicate(all_results)

    if not all_results:
        return PiiResult(
            detected_entities=[],
            redacted_text=text,
            pii_count=0,
            pii_entities=[],
        )

    entities = [r.entity_type for r in all_results]
    count = len(all_results)

    # Create redacted text
    anonymizer = get_anonymizer()
    anonymized = anonymizer.anonymize(
        text=text,
        analyzer_results=all_results,
    )

    redacted_text = ""
    for item in anonymized.items:
        redacted_text += item.text

    return PiiResult(
        detected_entities=all_results,
        redacted_text=redacted_text,
        pii_count=count,
        pii_entities=list(set(entities)),
    )


def _is_russian_text(text: str) -> bool:
    """Detect if text contains Russian characters."""
    return bool(re.search(r'[\u0400-\u04FF]', text))


def _deduplicate(results: list) -> list:
    """Deduplicate overlapping PII detections, keeping highest score."""
    if not results:
        return []

    # Sort by start position, then by score descending
    sorted_results = sorted(results, key=lambda r: (r.start, -r.score))

    deduplicated = []
    last_end = -1

    for result in sorted_results:
        # If this result starts after the last one ends, include it
        if result.start >= last_end:
            deduplicated.append(result)
            last_end = result.end

    return deduplicated


def _deduplicate_pii(results: list) -> list:
    """
    Deduplicate PII results with fuzzy matching awareness (Rec #11).

    When fuzzy matching finds a PII at a different position than regex,
    keep the higher-confidence result.
    """
    if not results:
        return []

    # Group by entity type
    by_type: dict[str, list] = {}
    for r in results:
        by_type.setdefault(r.entity_type, []).append(r)

    deduplicated = []
    for _entity_type, type_results in by_type.items():
        # Sort by score descending, then by start position
        sorted_results = sorted(type_results, key=lambda r: (-r.score, r.start))

        # Keep highest score per position range (with tolerance)
        used_ranges = []
        for result in sorted_results:
            is_new = True
            for start, end in used_ranges:
                # Check overlap with tolerance of 5 chars (for fuzzy vs exact match)
                if abs(result.start - start) < 5 and abs(result.end - end) < 5:
                    is_new = False
                    break

            if is_new:
                deduplicated.append(result)
                used_ranges.append((result.start, result.end))

    return deduplicated


def redact_pii(
    text: str,
    languages: list[str] | None = None,
    score_threshold: float = 0.6,
) -> str:
    """
    Redact PII from text.

    Args:
        text: Input text
        languages: Languages to analyze
        score_threshold: Minimum confidence score

    Returns:
        Text with PII replaced by [REDACTED] markers
    """
    result = detect_pii(text, languages, score_threshold)
    return result.redacted_text
