## Why
`guard` — runtime-слой AI-governance для regulated-доменов. Проблема: статическая оценка LLM при деплое (regulated-eval) не выявляет деградацию соответствия в продакшене — модель дрейфует, промпты меняются, PII утекает в исходящих запросах. Нужен непрерывный контроль каждого ответа.

Бизнес-контекст: фича «guard» в домене `guard`, продолжение `regulated-eval`.

Метрики: latency p95 ≤ 500 мс, error rate ≤ 1%, PII-leak rate = 0, injection detection recall ≥ 90% (с LLM).

## What Changes
- PII-redaction входа и выхода (ИНН, СНИЛС, паспорт РФ, email, телефон, ОГРН через Presidio + regex)
- Prompt-injection фильтр: NeMo Guardrails rails + pattern matching fallback
- Structured logging + tracing (FileSystem JSONL + OpenTelemetry OTLP)
- HTTP-сервер FastAPI с эндпоинтами `POST /check`, `GET /policy`, `GET /report`, `GET /health`
- Shadow/Blocking режимы для поэтапного внедрения

## Impact
- Затронутые capabilities: guard, regulated-eval (интеграция метрик)
- Затронутые команды: AI-platform, compliance, security
- Целевые метрики: p95 ≤ 500 мс, error rate ≤ 1%, PII-leak = 0, injection recall ≥ 90% (с LLM)
- Security-профиль: `{"regulatory":["152-ФЗ"],"ai":["RAG","agent"],"assets":["PII","secrets"]}`
- Constraints: Python 3.10+, NeMo Guardrails, Presidio, FastAPI, 152-ФЗ

## Operability-профиль
- **Технологии:** Python + NeMo Guardrails + Presidio + FastAPI
- **Мониторинг:** Prometheus + Grafana
- **Логирование:** Loki (JSONL через OTel)
- **Трейсинг:** Tempo (OTel)
- **Корреляция:** W3C traceparent

## Operability Promise
> Как мы узнаем, что фича работает в production?

- **SLO:**
  - Latency p95 ≤ 500ms
  - Availability ≥ 99%
  - Error rate ≤ 1%

- **Ключевые сигналы (инвариант OBS-C-01):**
  - **logs:** `guard.check.started`, `guard.check.completed`, `security.pii.redacted`, `security.injection.detected` (structured, JSONL, trace_id)
  - **metrics:** RED (rate, errors, duration histogram) для `/check`; бизнес-метрика `guard.pii_detected_total`, `guard.injection_blocked_total`
  - **traces:** span `guard.check` с атрибутами `prompt.length`, `pii.count`, `injection.blocked`, `trace_id`
  - **business signals:** `guard.compliance_passed` / `guard.compliance_failed` (count per time window)

- **Корреляция (OBS-C-02):** W3C `traceparent` пробрасывается через все HTTP-вызовы, `trace_id` присутствует в каждом логе и `ErrorResponse`.

- **Redaction (OBS-C-04):** Все сигналы с PII помечены `pii: true`, redaction применяется до записи в логи и отправки в LLM.

- **Что НЕ покрыто наблюдаемостью:**
  - Внутренняя производительность regex-детекторов (покрывается только через общий duration span)
  - Качество LLM-судьи (оценивается асинхронно через judge panel, не в hot-path)
  - Fallback-режим (pattern matching без LLM) — отдельный метрический флаг `injection_engine=prompt`
