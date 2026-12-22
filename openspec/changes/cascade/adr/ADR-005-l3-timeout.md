# ADR-005: L3 Timeout and Fallback Strategy
## Статус
Accepted
## Контекст
L3-уровень (NeMo Guardrails + GigaChat) имеет задержку 300-1500ms. Вопрос: какой таймаут, что делать при timeout/ошибке L3. Связан с TM-001 (Prompt Injection), TM-003 (Cascade Bypass), TM-009 (L3 Timeout Exploitation), NFR-001, NFR-005.
## Решение
**L3 с timeout 5s и fallback на L2 result (НЕ clear!).**

```python
async def l3_filter(prompt: str, l2_result: L2Result) -> L3Result:
    try:
        result = await asyncio.wait_for(
            gigachat_check(prompt),
            timeout=5.0
        )
        return L3Result(blocked=result.injection_detected, engine="l3")
    except asyncio.TimeoutError:
        logger.warning("L3 timeout, falling back to L2 result")
        return L3Result(blocked=l2_result.blocked, engine="l3-timeout", fallback_to_l2=True)
    except Exception as e:
        logger.error(f"L3 error: {e}")
        return L3Result(blocked=l2_result.blocked, engine="l3-error", fallback_to_l2=True)
```

**Fallback strategy:**
- **Timeout > 5s:** использовать L2 result (`l2_result.blocked`), НЕ clear
- **L3 error:** использовать L2 result, НЕ clear
- **L3 unavailable:** graceful degradation на L1+L2, лог предупреждения
- **Fallback counter:** счётчик fallback с алертом если > 5% запросов

## Последствия
**Плюсы:**
- Timeout предотвращает blocking на 1500ms
- Fallback на L2 result (не clear) — безопаснее, чем fail-open
- Graceful degradation: L3 недоступен → L1+L2 работают
- Fallback counter позволяет обнаружить атаку (намеренный timeout)

**Минусы:**
- L2 result может быть uncertain (score 0.03-0.05) → fallback может быть false positive/negative
- L2 result может быть blocked → legitimate запрос заблокирован (false positive)

**Риски:**
- L3 timeout exploitation (намеренный вызов timeout для bypass) → **Митигация:** fallback на L2 result, счётчик fallback с алертом (TM-009)
- FPR при fallback → **Митигация:** мониторинг fallback rate, alert если > 5%
- L3 unavailable → **Митигация:** health check, auto-retry с backoff

## Альтернативы
| Альтернатива | Отклонена | Причина |
|---|---|---|
| Fail-closed при timeout | Да | Блокирует legitimate запросы, bad UX |
| Fail-open (clear) при timeout | Да | Создаёт вектор атаки: злоумышленник вызывает timeout для bypass (TM-009) |
| Нет timeout (blocking) | Да | Запрос может висеть indefinitely, OOM |
| L3 retry 3x | Да | Увеличивает latency, L3 может быть consistently unavailable |
