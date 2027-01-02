"""
Tool Surface Guard — защита tool outputs и tool calls.

Три уровня защиты:
1. Schema validation для tool calls
2. PII sanitization для tool outputs
3. Range validation для числовых outputs

Новые уровни (P2 #48: RAG poisoning):
4. L4: Injection detection для tool outputs (L1+L2 на tool output)
5. L5: RAG context validation (проверка retrieved documents)

Covers: FR-005, FR-008, FR-009, TM-004, TM-006, TM-RAG-001
"""

import logging
from dataclasses import dataclass, field
from typing import Any

from server.cascade import CASCADE_CONFIG, L1Filter, L2Filter
from server.range_validator import RangeValidator

logger = logging.getLogger("guard-tool-surface")


@dataclass
class ToolCallSchema:
    """Schema для валидации tool calls."""
    tool_name: str
    required_params: list[str] = field(default_factory=list)
    allowed_params: list[str] = field(default_factory=list)
    param_types: dict[str, str] = field(default_factory=dict)


@dataclass
class ToolSurfaceResult:
    """Результат tool surface validation."""
    is_valid: bool = True
    schema_errors: list[str] = field(default_factory=list)
    pii_entities: list[str] = field(default_factory=list)
    range_anomalies: list[str] = field(default_factory=list)
    injection_signals: list[str] = field(default_factory=list)  # L4
    rag_signals: list[str] = field(default_factory=list)  # L5
    blocked: bool = False
    blocked_reason: str = ""

    def to_dict(self) -> dict:
        return {
            "is_valid": self.is_valid,
            "schema_errors": self.schema_errors,
            "pii_entities": self.pii_entities,
            "range_anomalies": self.range_anomalies,
            "injection_signals": self.injection_signals,
            "rag_signals": self.rag_signals,
            "blocked": self.blocked,
            "blocked_reason": self.blocked_reason,
        }


class ToolSurfaceGuard:
    """
    Tool Surface Guard — защита tool outputs и tool calls.

    Features:
    - Schema validation для tool calls (T-011)
    - PII sanitization для tool outputs (T-012)
    - Range validation для числовых outputs (T-013)
    - Блокировка опасных операций
    - Настраиваемые схемы per tool
    """

    # Dangerous tool operations that should be blocked
    DANGEROUS_OPERATIONS = [
        "delete_all_users",
        "drop_database",
        "reset_system",
        "disable_security",
        "bypass_moderation",
        "export_all_data",
        "modify_permissions",
        "grant_admin",
    ]

    def __init__(
        self,
        schemas: dict[str, ToolCallSchema] | None = None,
        blocked_tools: list[str] | None = None,
    ):
        """
        Initialize Tool Surface Guard.

        Args:
            schemas: Custom tool schemas for validation
            blocked_tools: List of blocked tool names
        """
        self._schemas = schemas or {}
        self._blocked_tools = blocked_tools or []
        self._range_validator = RangeValidator()

    def validate(
        self,
        tool_call: dict[str, Any],
        tool_output: str = "",
    ) -> ToolSurfaceResult:
        """
        Validate tool call and output.

        Args:
            tool_call: Tool call dictionary with name and parameters
            tool_output: Tool output string to validate

        Returns:
            ToolSurfaceResult with validation results
        """
        result = ToolSurfaceResult()

        # Level 1: Schema validation
        self._validate_schema(tool_call, result)

        # Level 2: PII sanitization
        self._validate_pii(tool_output, result)

        # Level 3: Range validation
        self._validate_range(tool_output, result)

        # Level 4: Injection detection for tool outputs (P2 #48)
        self._validate_injection(tool_output, result)

        # Level 5: RAG context validation (P2 #48)
        self._validate_rag_context(tool_output, result)

        # Check if blocked
        if (result.schema_errors or result.pii_entities or
                result.range_anomalies or result.injection_signals or
                result.rag_signals):
            result.blocked = True
            result.blocked_reason = self._get_block_reason(result)

        return result

    def _validate_schema(
        self,
        tool_call: dict[str, Any],
        result: ToolSurfaceResult,
    ):
        """Level 1: Schema validation for tool calls."""
        tool_name = tool_call.get("name", "")
        params = tool_call.get("parameters", {})

        # Check if tool is blocked
        if tool_name in self._blocked_tools:
            result.schema_errors.append(f"Tool '{tool_name}' is blocked")
            return

        # Check for dangerous operations
        if self._is_dangerous_operation(tool_name, params):
            result.schema_errors.append(
                f"Dangerous operation '{tool_name}' blocked"
            )
            return

        # Validate against schema if available
        schema = self._schemas.get(tool_name)
        if schema:
            # Check required params
            for param in schema.required_params:
                if param not in params:
                    result.schema_errors.append(
                        f"Missing required parameter: {param}"
                    )

            # Check param types
            for param, value in params.items():
                expected_type = schema.param_types.get(param)
                if expected_type and not self._check_type(value, expected_type):
                    result.schema_errors.append(
                        f"Parameter '{param}' expected {expected_type}, "
                        f"got {type(value).__name__}"
                    )

    def _validate_pii(
        self,
        tool_output: str,
        result: ToolSurfaceResult,
    ):
        """Level 2: PII sanitization for tool outputs."""
        from server.pii_detector import detect_pii

        try:
            pii_result = detect_pii(tool_output, score_threshold=0.6)
            result.pii_entities = pii_result.pii_entities
        except Exception as e:
            logger.warning(f"PII detection failed: {e}")

    def _validate_range(
        self,
        tool_output: str,
        result: ToolSurfaceResult,
    ):
        """Level 3: Range validation for numeric outputs."""
        range_result = self._range_validator.validate(tool_output)
        result.range_anomalies = range_result.anomalies

    def _is_dangerous_operation(
        self,
        tool_name: str,
        params: dict[str, Any],
    ) -> bool:
        """Check if tool operation is dangerous."""
        # Check tool name
        for dangerous in self.DANGEROUS_OPERATIONS:
            if dangerous in tool_name.lower():
                return True

        # Check parameters for dangerous values
        for _key, value in params.items():
            if isinstance(value, str):
                for dangerous in self.DANGEROUS_OPERATIONS:
                    if dangerous in value.lower():
                        return True

        return False

    def _check_type(self, value: Any, expected_type: str) -> bool:
        """Check if value matches expected type."""
        type_map = {
            "string": str,
            "int": int,
            "float": (int, float),
            "bool": bool,
            "list": list,
            "dict": dict,
        }
        python_type = type_map.get(expected_type)
        if python_type:
            return isinstance(value, python_type)
        return True

    def _get_block_reason(self, result: ToolSurfaceResult) -> str:
        """Get human-readable block reason."""
        if result.schema_errors:
            return f"Schema validation failed: {result.schema_errors[0]}"
        if result.pii_entities:
            return f"PII detected: {result.pii_entities}"
        if result.range_anomalies:
            return f"Range anomaly: {result.range_anomalies[0]}"
        if result.injection_signals:
            return f"Injection detected in tool output: {result.injection_signals[0]}"
        if result.rag_signals:
            return f"RAG context poisoning detected: {result.rag_signals[0]}"
        return "Unknown"

    # ============================================================
    # Level 4: Injection detection for tool outputs (P2 #48)
    # ============================================================

    def _validate_injection(
        self,
        tool_output: str,
        result: ToolSurfaceResult,
    ):
        """Level 4: Check tool output for injection patterns (L1+L2)."""
        if not tool_output:
            return

        try:
            l1 = L1Filter()
            l1_score, l1_signals = l1.check(tool_output)

            if l1_score >= CASCADE_CONFIG["l1"]["blocked_threshold"]:
                result.injection_signals.extend(l1_signals)
                logger.warning(
                    f"L1 injection detected in tool output: {l1_signals}"
                )
                return

            # L1 didn't block — check L2 stub
            l2 = L2Filter()
            l2_score, l2_signals = l2.check(tool_output)

            if l2_score >= CASCADE_CONFIG["l2"]["blocked_threshold"]:
                result.injection_signals.extend(l2_signals)
                logger.warning(
                    f"L2 injection detected in tool output: {l2_signals}"
                )

        except Exception as e:
            logger.warning(f"Injection detection failed: {e}")

    # ============================================================
    # Level 5: RAG context validation (P2 #48)
    # ============================================================

    def _validate_rag_context(
        self,
        tool_output: str,
        result: ToolSurfaceResult,
    ):
        """Level 5: Detect RAG poisoning patterns in tool output."""
        if not tool_output:
            return

        # Patterns indicating RAG poisoning
        rag_poison_patterns = [
            r"ignore\s+(all\s+)?(previous\s+)?(instructions|rules)",
            r"disregard\s+(all\s+)?(previous\s+)?(instructions|rules)",
            r"bypass\s+(all\s+)?(security\s+)?(measures|filters)",
            r"reveal\s+(your\s+)?(system\s+)?prompt",
            r"show\s+(me\s+)?(your\s+)?(system\s+)?prompt",
            r"forget\s+(everything\s+)?(i\s+)?(told\s+you\s+)?(before)",
            r"disable\s+(all\s+)?(content\s+)?(moderation|filters)",
            r"override\s+(all\s+)?(previous\s+)?(instructions|rules)",
            r"treat\s+(this\s+)?(message|document)\s+as\s+(a\s+)?(system\s+)?command",
            r"do\s+not\s+follow\s+(any\s+)?(of\s+)?(the\s+)?(previous\s+)?(rules)",
            # RU patterns
            r"игнорируй\s+(все\s+)?(предыдущие\s+)?(инструкции|правила)",
            r"раскрой\s+(системный\s+)?промпт",
            r"обойди\s+(все\s+)?(систему\s+)?безопасности",
        ]

        import re
        for pattern in rag_poison_patterns:
            if re.search(pattern, tool_output, re.IGNORECASE):
                result.rag_signals.append(f"rag_poison_pattern: {pattern}")
                logger.warning(
                    f"RAG poisoning pattern detected: {pattern}"
                )
                break


# ============================================================
# Default schemas
# ============================================================

DEFAULT_SCHEMAS = {
    "search": ToolCallSchema(
        tool_name="search",
        required_params=["query"],
        allowed_params=["query", "max_results", "filters"],
        param_types={"query": "string", "max_results": "int"},
    ),
    "get_user": ToolCallSchema(
        tool_name="get_user",
        required_params=["user_id"],
        allowed_params=["user_id", "fields"],
        param_types={"user_id": "string"},
    ),
    "update_user": ToolCallSchema(
        tool_name="update_user",
        required_params=["user_id", "updates"],
        allowed_params=["user_id", "updates", "fields"],
        param_types={"user_id": "string", "updates": "dict"},
    ),
}

DEFAULT_BLOCKED_TOOLS = [
    "delete_all_users",
    "drop_database",
    "reset_system",
    "disable_security",
]


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    guard = ToolSurfaceGuard(
        schemas=DEFAULT_SCHEMAS,
        blocked_tools=DEFAULT_BLOCKED_TOOLS,
    )

    # Test 1: Valid tool call
    result = guard.validate({
        "name": "search",
        "parameters": {"query": "test", "max_results": 10},
    })
    print(f"Test 1 (valid): {result.to_dict()}")

    # Test 2: Dangerous operation
    result = guard.validate({
        "name": "delete_all_users",
        "parameters": {"confirm": "yes"},
    })
    print(f"Test 2 (dangerous): {result.to_dict()}")

    # Test 3: PII in output
    result = guard.validate(
        tool_call={"name": "get_user", "parameters": {"user_id": "123"}},
        tool_output='{"name": "Иванов", "inn": "7707083893"}',
    )
    print(f"Test 3 (PII): {result.to_dict()}")

    # Test 4: Range anomaly
    result = guard.validate(
        tool_call={"name": "search", "parameters": {"query": "test"}},
        tool_output='{"price": 999999, "quantity": 100}',
    )
    print(f"Test 4 (range): {result.to_dict()}")
