# ADR-001: Cascade Architecture — Hybrid (Parallel PII+L1, Sequential L1→L2→L3)
## Статус
Accepted
## Контекст
Текущая архитектура выполняет PII detection и injection detection последовательно, что увеличивает задержку. Требуется решение: последовательный каскад (L1 → L2 → L3) или параллельное выполнение. Связан с TM-001 (Prompt Injection), TM-003 (Cascade Bypass), NFR-SEC-001, NFR-SEC-002, NFR-SEC-003.
## Решение
**Гибридный подход (чёткий порядок):**

```
PII detection ∥ L1 Filter (параллельно)
       ↓               ↓
   redacted_prompt  l1_result
       ↓               ↓
   L2 Filter (на redacted_prompt)  ← PII завершён ДО L2
       ↓
   L3 Filter (на redacted_prompt, только uncertain)
```

**Порядок выполнения:**
1. **PII detection и L1 filter запускаются параллельно** (`asyncio.gather`), задержка = max(pii_time, l1_time)
2. **L2 filter запускается ПОСЛЕ завершения обоих:** получает `pii_result.redacted_prompt` и `l1_result`
3. **L3 filter запускается ПОСЛЕ L2:** получает `pii_result.redacted_prompt` и `l2_result`

```python
# Parallel PII + L1
async def run_cascade(prompt):
    # Шаг 1: PII и L1 параллельно
    pii_result, l1_result = await asyncio.gather(
        detect_pii(prompt),
        l1_filter(prompt)
    )
    
    # Шаг 2: L2 на redacted_prompt (PII завершён ДО L2)
    if l1_result.score in UNCERTAIN_RANGE:
        l2_result = await l2_filter(pii_result.redacted_prompt)
    else:
        l2_result = L2Result(clear=True, score=l1_result.score)
    
    # Шаг 3: L3 на redacted_prompt (только uncertain)
    if l2_result.score in UNCERTAIN_RANGE:
        l3_result = await l3_filter(pii_result.redacted_prompt)
    else:
        l3_result = L3Result(clear=True, score=l2_result.score)
```

**Критически важно:** PII redaction завершается ДО вызова L2. L2 и L3 работают только с redacted-текстом. Это обеспечивает:
- Privacy by design: PII не попадает в Prompt Guard или GigaChat
- Deterministic order: нет race conditions, PII всегда завершается до L2
- ADR-003 совместимость: redaction point — before L2

## Последствия
**Плюсы:**
- Параллельный PII + L1 снижает latency в 2x (max, не sum)
- Последовательный L1 → L2 → L3 экономит ресурсы (L3 только для uncertain)
- PII redaction гарантированно завершается до L2/L3 (privacy by design)
- Graceful degradation: при недоступности L2 — L1-only

**Минусы:**
- Asyncio добавляет complexity к error handling
- L3 timeout может заблокировать весь запрос

**Риски:**
- L3 задержка 1500ms → **Митигация:** timeout 5s, async fallback, cache результатов (ADR-005)
- Race condition в asyncio → **Митигация:** structured logging с trace_id
- PII redaction меняет семантику промпта → **Митигация:** тестирование accuracy на calibration set (ADR-003)

## Альтернативы
| Альтернатива | Отклонена | Причина |
|---|---|---|
| Полностью параллельный L1 + L2 + L3 | Да | L3 дорогой (300-1500ms), нет смысла для clear cases |
| Полностью последовательный | Да | PII и injection независимы, parallel = 2x faster |
| L2 на original prompt | Да | PII попадает в Prompt Guard, violation privacy by design (ADR-003) |
