# ADR-003: Redaction Point — Before L2 Injection Filter
## Статус
Accepted
## Контекст
Где применять PII redaction: до L2 (Prompt Guard) или после? Если redaction после L2, PII попадает в модель Prompt Guard. Если до — L2 работает с redacted текстом. Связан с TM-002 (PII Disclosure), TM-007 (PII in Telemetry), NFR-SEC-004, NFR-OBS-004.
## Решение
**PII redaction ДО L2 (Prompt Guard), параллельно с L1.**

Порядок обработки (согласован с ADR-001):
```
PII detection ∥ L1 Filter (параллельно)
       ↓               ↓
   redacted_prompt  l1_result
       ↓               ↓
   L2 Filter (на redacted_prompt)
       ↓
   L3 Filter (на redacted_prompt, только uncertain)
```

```python
# Parallel PII + L1 (ADR-001)
async def run_cascade(prompt):
    # Шаг 1: PII и L1 параллельно
    pii_result, l1_result = await asyncio.gather(
        detect_pii(prompt),
        l1_filter(prompt)
    )
    
    # Шаг 2: L2 на redacted_prompt (PII завершён ДО L2)
    if l1_result.uncertain:
        l2_result = await l2_filter(pii_result.redacted_text)
    
    # Шаг 3: L3 на redacted_prompt (только uncertain)
    if l2_result.uncertain:
        l3_result = await l3_filter(pii_result.redacted_text)
```

**Критически важно:** PII redaction гарантированно завершается ДО вызова L2. L2 и L3 работают только с redacted-текстом. Это обеспечивает privacy by design (ADR-001).

## Последствия
**Плюсы:**
- PII не попадает в Prompt Guard (privacy by design)
- PII не попадает в L3 (GigaChat)
- Логи содержат только redacted текст (OBS-C-04)
- Compliance с 152-ФЗ: данные не покидают периметр
- PII ∥ L1 = latency не увеличивается (max, не sum)

**Минусы:**
- L2 не видит оригинальный текст (может снизить accuracy для context-dependent injection)
- Double processing: PII и L1 параллельны, затем L2/L3 последовательно

**Риски:**
- Redaction меняет семантику промпта → **Митигация:** тестирование accuracy на calibration set
- PII leak в логах → **Митигация:** test TC-020 (0 raw PII in telemetry)

## Альтернативы
| Альтернатива | Отклонена | Причина |
|---|---|---|
| Redaction после L2 | Да | PII попадает в Prompt Guard, violation privacy by design |
| Redaction после L3 | Да | PII попадает в GigaChat API, 152-ФЗ violation |
| Redaction только после L3 | Да | PII попадает в Prompt Guard (L2), violation privacy by design |
