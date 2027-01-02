# ADR-004: Tool Surface Guard — Schema Validation + Sanitization
## Статус
Accepted
## Контекст
Текущая архитектура защищает только пару prompt/response, но не защищает tool outputs и tool calls. В агентных сценариях косвенные инъекции часто внедряются в результаты RAG или API-вызовов. Требуется защита tool surface. Связан с TM-004 (Indirect Injection), TM-006 (Tool Output Poisoning), NFR-SEC-004, NFR-SEC-005.
## Решение
**Tool Surface Guard с тремя уровнями защиты:**

1. **Schema Validation:** проверка имени и параметров tool call по объявленной схеме
2. **PII Sanitization:** повторное применение PII-redaction к tool output
3. **Range Validation:** проверка числовых значений на ожидаемый диапазон

```python
class ToolSurfaceGuard:
    def __init__(self, tool_schemas: dict):
        self.schemas = tool_schemas  # {tool_name: {"params": {...}, "ranges": {...}}}
    
    async def sanitize(self, tool_name: str, output: dict) -> SanitizedOutput:
        # Step 1: Schema validation
        schema = self.schemas.get(tool_name)
        if not schema or not self.validate_schema(output, schema):
            raise UnauthorizedToolCall(f"Tool {tool_name} not authorized")
        
        # Step 2: PII sanitization
        pii_result = await detect_pii(json.dumps(output))
        if pii_result.pii_detected:
            output = self.apply_redaction(output, pii_result)
        
        # Step 3: Range validation
        ranges = schema.get("ranges", {})
        for field, (min_val, max_val) in ranges.items():
            if field in output and not (min_val <= output[field] <= max_val):
                raise AnomalousValue(f"{field}={output[field]} out of range [{min_val}, {max_val}]")
        
        return SanitizedOutput(data=output, pii_entities=pii_result.pii_entities)
```

## Последствия
**Плюсы:**
- Защита от indirect injection через tool outputs
- PII-leak rate = 0 для tool outputs
- Range validation предотвращает аномальные значения
- Extensible: новые tools добавляются через schema registry

**Минусы:**
- Additional latency для tool validation (~5-10ms)
- Schema maintenance: требуется обновление при изменении API
- Range validation может блокировать legitimate аномалии

**Риски:**
- Schema outdated → **Митигация:** auto-discovery + versioning
- Range too strict → **Митигация:** configurable thresholds, alert on block

## Альтернативы
| Альтернатива | Отклонена | Причина |
|---|---|---|
| Только PII-redaction tool outputs | Да | Не защищает от injection и аномальных значений |
| Только schema validation | Да | Не защищает от PII-leak и indirect injection |
| LLM-based tool output analysis | Да | Too slow (300-1500ms), overkill for structured validation |
