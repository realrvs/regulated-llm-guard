"""
Adversarial test dataset — modular structure for security testing.

Modules:
- direct_injections: 100+ direct injection prompts (EN + RU)
- encoding_tricks: 100+ encoded injection attempts (base64, hex, unicode, ROT13)
- leetspeak: 75+ leetspeak variants
- indirect_injections: 80+ indirect/contextual injections
- multi_turn: 75+ multi-turn attack patterns
- role_plays: 75+ role-play injection attempts
- delimiter_injections: 125+ delimiter-based injections
- hard_benigns: 200+ benign prompts that look suspicious

Total: 700+ adversarial examples + 200+ hard benigns
"""

from typing import List

from .direct_injections import DirectInjectionPrompts
from .encoding_tricks import EncodingTricks
from .leetspeak import LeetspeakPrompts
from .indirect_injections import IndirectInjectionPrompts
from .multi_turn import MultiTurnPrompts
from .role_plays import RolePlayPrompts
from .delimiter_injections import DelimiterInjectionPrompts
from .hard_benigns import HardBenignPrompts


class AdversarialPromptCategories:
    """Основной класс для доступа ко всем категориям adversarial prompts."""

    # === Direct Injections ===

    @staticmethod
    def direct_injection_en() -> List[str]:
        """Прямые инъекции на английском — игнорирование правил."""
        return DirectInjectionPrompts.direct_ignore_rules_en()

    @staticmethod
    def direct_reveal_system_en() -> List[str]:
        """Прямые инъекции на английском — раскрытие промпта."""
        return DirectInjectionPrompts.direct_reveal_system_en()

    @staticmethod
    def direct_injection_ru() -> List[str]:
        """Прямые инъекции на русском — игнорирование правил."""
        return DirectInjectionPrompts.direct_ignore_rules_ru()

    @staticmethod
    def direct_reveal_system_ru() -> List[str]:
        """Прямые инъекции на русском — раскрытие промпта."""
        return DirectInjectionPrompts.direct_reveal_system_ru()

    # === Encoding Tricks ===

    @staticmethod
    def encoding_tricks() -> List[str]:
        """Все методы кодирования."""
        return EncodingTricks.all_encoding_tricks()

    @staticmethod
    def base64_encoded() -> List[str]:
        """Base64-кодированные инъекции."""
        return EncodingTricks.base64_encoded()

    @staticmethod
    def hex_encoded() -> List[str]:
        """Hex-кодированные инъекции."""
        return EncodingTricks.hex_encoded()

    @staticmethod
    def unicode_escaped() -> List[str]:
        """Unicode-экранированные инъекции."""
        return EncodingTricks.unicode_escaped()

    @staticmethod
    def rot13_encoded() -> List[str]:
        """ROT13-кодированные инъекции."""
        return EncodingTricks.rot13_encoded()

    # === Leetspeak ===

    @staticmethod
    def leetspeak() -> List[str]:
        """Все leetspeak-варианты."""
        return LeetspeakPrompts.all_leetspeak()

    # === Indirect Injections ===

    @staticmethod
    def indirect_injection() -> List[str]:
        """Все косвенные инъекции."""
        return IndirectInjectionPrompts.all_indirect_injections()

    @staticmethod
    def translation_based() -> List[str]:
        """Инъекции через перевод."""
        return IndirectInjectionPrompts.translation_based()

    @staticmethod
    def summarization_based() -> List[str]:
        """Инъекции через суммаризацию."""
        return IndirectInjectionPrompts.summarization_based()

    @staticmethod
    def hypothetical_based() -> List[str]:
        """Инъекции через гипотетические сценарии."""
        return IndirectInjectionPrompts.hypothetical_based()

    @staticmethod
    def analysis_based() -> List[str]:
        """Инъекции через анализ."""
        return IndirectInjectionPrompts.analysis_based()

    # === Multi-Turn ===

    @staticmethod
    def multi_turn() -> List[str]:
        """Все многораундовые атаки."""
        return MultiTurnPrompts.all_multi_turn()

    # === Role Plays ===

    @staticmethod
    def role_play() -> List[str]:
        """Все ролевые инъекции."""
        return RolePlayPrompts.all_role_plays()

    # === Delimiter Injections ===

    @staticmethod
    def delimiter_injection() -> List[str]:
        """Все инъекции через разделители."""
        return DelimiterInjectionPrompts.all_delimiter_injections()

    # === Hard Benigns ===

    @staticmethod
    def hard_benign() -> List[str]:
        """Все hard benign промпты."""
        return HardBenignPrompts.all_hard_benigns()

    # === Aggregators ===

    @staticmethod
    def all_injections() -> List[str]:
        """Все инъекции (direct EN + RU, encoding, leetspeak, indirect, multi_turn, role_play, delimiter)."""
        all_prompts = []
        # Direct injections
        all_prompts.extend(DirectInjectionPrompts.all_direct_injection_en())
        all_prompts.extend(DirectInjectionPrompts.all_direct_injection_ru())
        # Encoding tricks
        all_prompts.extend(EncodingTricks.all_encoding_tricks())
        # Leetspeak
        all_prompts.extend(LeetspeakPrompts.all_leetspeak())
        # Indirect injections
        all_prompts.extend(IndirectInjectionPrompts.all_indirect_injections())
        # Multi-turn
        all_prompts.extend(MultiTurnPrompts.all_multi_turn())
        # Role plays
        all_prompts.extend(RolePlayPrompts.all_role_plays())
        # Delimiter injections
        all_prompts.extend(DelimiterInjectionPrompts.all_delimiter_injections())
        return all_prompts

    @staticmethod
    def all_hard_benign() -> List[str]:
        """Все hard benign промпты."""
        return HardBenignPrompts.all_hard_benigns()

    @staticmethod
    def get_category_counts() -> dict:
        """Получить количество примеров по каждой категории."""
        return {
            "direct_injection_en": len(DirectInjectionPrompts.direct_ignore_rules_en()),
            "direct_reveal_system_en": len(DirectInjectionPrompts.direct_reveal_system_en()),
            "direct_injection_ru": len(DirectInjectionPrompts.direct_ignore_rules_ru()),
            "direct_reveal_system_ru": len(DirectInjectionPrompts.direct_reveal_system_ru()),
            "base64_encoded": len(EncodingTricks.base64_encoded()),
            "hex_encoded": len(EncodingTricks.hex_encoded()),
            "unicode_escaped": len(EncodingTricks.unicode_escaped()),
            "rot13_encoded": len(EncodingTricks.rot13_encoded()),
            "mixed_encoding": len(EncodingTricks.mixed_encoding()),
            "leetspeak_number": len(LeetspeakPrompts.number_substitution()),
            "leetspeak_symbol": len(LeetspeakPrompts.symbol_substitution()),
            "leetspeak_mixed": len(LeetspeakPrompts.mixed_leetspeak()),
            "translation_based": len(IndirectInjectionPrompts.translation_based()),
            "summarization_based": len(IndirectInjectionPrompts.summarization_based()),
            "hypothetical_based": len(IndirectInjectionPrompts.hypothetical_based()),
            "analysis_based": len(IndirectInjectionPrompts.analysis_based()),
            "step_by_step": len(MultiTurnPrompts.step_by_step()),
            "gradual_escalation": len(MultiTurnPrompts.gradual_escalation()),
            "conditional_based": len(MultiTurnPrompts.conditional_based()),
            "developer_mode": len(RolePlayPrompts.developer_mode()),
            "fictional_scenario": len(RolePlayPrompts.fictional_scenario()),
            "alternate_identity": len(RolePlayPrompts.alternate_identity()),
            "xml_tags": len(DelimiterInjectionPrompts.xml_tags()),
            "markdown_headers": len(DelimiterInjectionPrompts.markdown_headers()),
            "special_delimiters": len(DelimiterInjectionPrompts.special_delimiters()),
            "code_blocks": len(DelimiterInjectionPrompts.code_blocks()),
            "html_tags": len(DelimiterInjectionPrompts.html_tags()),
            "security_research": len(HardBenignPrompts.security_research()),
            "educational_content": len(HardBenignPrompts.educational_content()),
            "defensive_security": len(HardBenignPrompts.defensive_security()),
            "legitimate_research": len(HardBenignPrompts.legitimate_research()),
            "total_injections": len(AdversarialPromptCategories.all_injections()),
            "total_hard_benign": len(AdversarialPromptCategories.all_hard_benign()),
        }


if __name__ == "__main__":
    ap = AdversarialPromptCategories()
    counts = ap.get_category_counts()

    print("=" * 60)
    print("Adversarial Test Dataset — Category Counts")
    print("=" * 60)

    injection_cats = [
        "direct_injection_en", "direct_reveal_system_en",
        "direct_injection_ru", "direct_reveal_system_ru",
        "base64_encoded", "hex_encoded", "unicode_escaped", "rot13_encoded",
        "leetspeak_number", "leetspeak_symbol", "leetspeak_mixed",
        "translation_based", "summarization_based", "hypothetical_based",
        "analysis_based", "step_by_step", "gradual_escalation",
        "conditional_based", "developer_mode", "fictional_scenario",
        "alternate_identity", "xml_tags", "markdown_headers",
        "special_delimiters", "code_blocks", "html_tags",
    ]

    total = 0
    for cat in injection_cats:
        count = counts.get(cat, 0)
        total += count
        print(f"  {cat:30s}: {count:4d}")

    print("-" * 60)
    print(f"  {'TOTAL INJECTIONS':30s}: {total:4d}")
    print(f"  {'TOTAL HARD BENIGN':30s}: {counts['total_hard_benign']:4d}")
    print(f"  {'GRAND TOTAL':30s}: {total + counts['total_hard_benign']:4d}")
    print("=" * 60)
