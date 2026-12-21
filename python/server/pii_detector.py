"""
PII Detection Module — Presidio-based PII redaction

This module provides standalone PII detection and redaction using
Microsoft Presidio + Russian PII recognizers (INN, SNILS, OGRN).

Works independently of NeMo Guardrails LLM requirements.
"""

import logging
import re
from typing import Optional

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
_analyzer: Optional[AnalyzerEngine] = None
_anonymizer: Optional[AnonymizerEngine] = None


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

# INN patterns
_INN10_PATTERN = re.compile(r'\b[1-9]\d{9}\b')  # 10-digit INN
_INN12_PATTERN = re.compile(r'\b[1-9]\d{11}\b')  # 12-digit INN

# SNILS pattern: XXX-XXX-XXX XX
_SNILS_PATTERN = re.compile(r'\b\d{3}-\d{3}-\d{2}\s\d{2}\b')

# Passport pattern: XXXX XXXXXX
_PASSPORT_PATTERN = re.compile(r'\b\d{4}\s\d{6}\b')

# Phone pattern: +7 (XXX) XXX-XX-XX
_PHONE_PATTERN = re.compile(r'\+7\s*\(\d{3}\)\s*\d{3}-\d{2}-\d{2}')


def _detect_ru_pii_regex(text: str) -> list:
    """
    Detect Russian PII using regex patterns.
    
    Returns list of mock analyzer results.
    """
    results = []
    
    # INN-10
    for match in _INN10_PATTERN.finditer(text):
        results.append(_create_mock_result('INN_RU', match.start(), match.end(), 0.8))
    
    # INN-12
    for match in _INN12_PATTERN.finditer(text):
        results.append(_create_mock_result('INN_RU', match.start(), match.end(), 0.8))
    
    # SNILS
    for match in _SNILS_PATTERN.finditer(text):
        results.append(_create_mock_result('SNILS', match.start(), match.end(), 0.9))
    
    # Passport
    for match in _PASSPORT_PATTERN.finditer(text):
        results.append(_create_mock_result('PASSPORT_RU', match.start(), match.end(), 0.85))
    
    # Phone
    for match in _PHONE_PATTERN.finditer(text):
        results.append(_create_mock_result('PHONE_NUMBER', match.start(), match.end(), 0.8))
    
    return results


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
    languages: Optional[list[str]] = None,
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


def redact_pii(
    text: str,
    languages: Optional[list[str]] = None,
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
