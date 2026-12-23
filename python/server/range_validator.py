"""
Range Validation — проверка числовых значений на аномалии.

Проверяет числовые значения в tool outputs на ожидаемые диапазоны.
Аномальные значения блокируются (например, price=999999 при диапазоне 0-10000).
Настраиваемые thresholds per field.
"""

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger("guard-range-validation")


@dataclass
class RangeConfig:
    """Конфигурация range validation для поля."""
    min_value: float = float("-inf")
    max_value: float = float("inf")
    field_name: str = ""
    is_percentage: bool = False
    is_positive: bool = False


@dataclass
class RangeValidationResult:
    """Результат range validation."""
    is_valid: bool = True
    anomalies: list[str] = field(default_factory=list)
    fields_checked: int = 0
    fields_anomalous: int = 0
    blocked: bool = False

    def to_dict(self) -> dict:
        return {
            "is_valid": self.is_valid,
            "anomalies": self.anomalies,
            "fields_checked": self.fields_checked,
            "fields_anomalous": self.fields_anomalous,
            "blocked": self.blocked,
        }


class RangeValidator:
    """
    Range validator — проверка числовых значений на аномалии.

    Features:
    - Настраиваемые диапазоны per field
    - Автоматическое обнаружение чисел в JSON
    - Проверка percentage (0-100)
    - Проверка positive values
    - Блокировка аномальных значений
    """

    # Default range configs
    DEFAULT_RANGES = {
        "price": RangeConfig(min_value=0, max_value=1000000),
        "quantity": RangeConfig(min_value=0, max_value=1000000),
        "score": RangeConfig(min_value=0, max_value=100),
        "percentage": RangeConfig(min_value=0, max_value=100, is_percentage=True),
        "rating": RangeConfig(min_value=1, max_value=5),
        "age": RangeConfig(min_value=0, max_value=150),
        "temperature": RangeConfig(min_value=-50, max_value=100),
        "probability": RangeConfig(min_value=0, max_value=1),
    }

    # Number pattern for JSON extraction
    _NUMBER_PATTERN = re.compile(r'-?\d+\.?\d*')

    def __init__(self, custom_ranges: dict[str, RangeConfig] | None = None):
        """
        Initialize range validator.

        Args:
            custom_ranges: Custom range configs per field name
        """
        self._ranges = dict(self.DEFAULT_RANGES)
        if custom_ranges:
            self._ranges.update(custom_ranges)

    def validate(
        self,
        text: str,
        field_ranges: dict[str, RangeConfig] | None = None,
    ) -> RangeValidationResult:
        """
        Validate numeric values in text.

        Args:
            text: Text to validate (JSON or plain text)
            field_ranges: Optional field-specific ranges

        Returns:
            RangeValidationResult with anomalies
        """
        result = RangeValidationResult()
        ranges = field_ranges or self._ranges

        # Try to parse as JSON
        try:
            data = json.loads(text)
            self._validate_object(data, ranges, result)
        except (json.JSONDecodeError, TypeError):
            # Try to extract numbers from plain text
            self._validate_text(text, ranges, result)

        result.blocked = result.fields_anomalous > 0
        return result

    def _validate_object(
        self,
        obj: Any,
        ranges: dict[str, RangeConfig],
        result: RangeValidationResult,
    ):
        """Validate object (dict/list) recursively."""
        if isinstance(obj, dict):
            for key, value in obj.items():
                result.fields_checked += 1
                if isinstance(value, (int, float)):
                    self._validate_number(key, value, ranges, result)
                elif isinstance(value, (dict, list)):
                    self._validate_object(value, ranges, result)
        elif isinstance(obj, list):
            for item in obj:
                result.fields_checked += 1
                if isinstance(item, (int, float)):
                    self._validate_number("item", item, ranges, result)
                elif isinstance(item, (dict, list)):
                    self._validate_object(item, ranges, result)

    def _validate_number(
        self,
        field_name: str,
        value: float,
        ranges: dict[str, RangeConfig],
        result: RangeValidationResult,
    ):
        """Validate a single number against configured ranges."""
        # Check if there's a specific range for this field
        range_config = ranges.get(field_name)
        if range_config:
            if value < range_config.min_value or value > range_config.max_value:
                result.anomalies.append(
                    f"{field_name}={value} out of range "
                    f"[{range_config.min_value}-{range_config.max_value}]"
                )
                result.fields_anomalous += 1
        else:
            # Check against all configured ranges
            for name, config in ranges.items():
                if value < config.min_value or value > config.max_value:
                    result.anomalies.append(
                        f"{field_name}={value} exceeds {name} range "
                        f"[{config.min_value}-{config.max_value}]"
                    )
                    result.fields_anomalous += 1
                    break

    def _validate_text(
        self,
        text: str,
        ranges: dict[str, RangeConfig],
        result: RangeValidationResult,
    ):
        """Validate numbers extracted from plain text."""
        # Extract all numbers
        numbers = self._NUMBER_PATTERN.findall(text)
        for num_str in numbers:
            try:
                value = float(num_str)
                result.fields_checked += 1
                # Check against default ranges
                for name, config in ranges.items():
                    if value < config.min_value or value > config.max_value:
                        result.anomalies.append(
                            f"Number {value} exceeds {name} range "
                            f"[{config.min_value}-{config.max_value}]"
                        )
                        result.fields_anomalous += 1
                        break
            except ValueError:
                continue


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    validator = RangeValidator()

    # Test with JSON
    json_text = '{"price": 999999, "quantity": 100, "score": 0.95}'
    result = validator.validate(json_text)
    print(f"JSON validation: {result.to_dict()}")

    # Test with plain text
    text = "The price is 999999 and quantity is 100"
    result = validator.validate(text)
    print(f"Text validation: {result.to_dict()}")
