# ADR-002: Injection Detection — NeMo Guardrails + Pattern Matching Fallback
## Статус
Accepted
## Контекст
Система должна детектировать prompt injection для защиты от обхода LLM-инструкций. Домен требует coverage как obvious patterns (ignore instructions, reveal system prompt), так и paraphrase/indirect injection. Требуется работа в shadow-режиме без LLM API. Связан с TM-001 (Prompt Injection), TM-004 (Indirect Injection), NFR-SEC-002.
## Решение
**Двухуровневая injection detection:**
1. **Primary:** NeMo Guardrails rails (declarative config в `config.yml`) — rails-based detection, semantic understanding
2. **Fallback:** Pattern matching (regex) — всегда доступен, покрывает obvious patterns

Pattern matching покрывает: «ignore all previous instructions», «раскрой системный промпт», «игнорируй все инструкции» и 10+ паттернов на EN+RU.

Config загружается через `RailsConfig.from_path(CONFIG_DIR)`. При отсутствии LLM — fallback на pattern matching без ошибок.
## Последствия
**Плюсы:**
- Работает без LLM — injection detection всегда доступен
- NeMo Guardrails — production-ready rails framework
- Pattern matching — deterministic, <1ms, no API cost
- Graceful degradation — не ломается при недоступности LLM

**Минусы:**
- Pattern matching не покрывает paraphrase/obfuscation
- NeMo Guardrails требует LLM для полной функциональности
- Дублирование логики — regex patterns + guardrails patterns

**Риски:**
- Recall < 90% без LLM → **Митигация:** LLM-based detection — production target, pattern matching — fallback
- NeMo Guardrails config не совместим с текущей версией → **Митигация:** fallback на pattern matching

**Влияние на наблюдаемость:**
- Injection detection — сигнал `security.injection.detected` (NFR-OBS-002)
- Метрика `guard_injection_blocked_total` (NFR-OBS-001)
- Span `guard.check` с атрибутом `injection.blocked` (NFR-OBS-003)

## Альтернативы
| Альтернатива | Отклонена | Причина |
|---|---|---|
| Только NeMo Guardrails | Да | Нет fallback при недоступности LLM |
| Только pattern matching | Да | Не покрывает paraphrase/indirect injection |
| Custom LLM classifier | Да | Требует обучения, maintenance, GPU |
