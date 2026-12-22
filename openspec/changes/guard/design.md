## Context
Фича «guard» в домене `guard`: runtime-слой AI-governance для regulated-доменов. Продолжение `regulated-eval`: eval — статическая оценка при деплое, guard — непрерывный контроль в продакшене. Ограничения: Python 3.10+, NeMo Guardrails, Presidio, 152-ФЗ, Prometheus/Grafana.

## Goals / Non-Goals
**Goals:**
- PII-redaction входа/выхода (Presidio + regex для RU-PII)
- Prompt-injection фильтр: NeMo Guardrails rails + pattern matching fallback
- Structured logging + tracing (FileSystem JSONL + OpenTelemetry OTLP)
- HTTP-сервис FastAPI с эндпоинтами check/policy/report/health
- Shadow/Blocking режимы для поэтапного внедрения

**Non-Goals:**
- Обучение моделей
- Замена WAF
- CLI-обёртка (FastAPI — primary artifact)
- Judge panel на MVP (переносится в backlog)
- On-prem LLM для injection detection (требует отдельного ADR)

## Decisions
### Компонентная архитектура
Слои: HTTP-сервер → PII Detector → Injection Filter → Trace Writer → Config Loader.

**Primary artifact:** FastAPI server (`server/app.py`) — принимает запросы `/check`, `/policy`, `/report`, `/health`.

**Secondary artifacts:**
- `server/pii_detector.py` — standalone PII detection (Presidio + regex для RU-PII)
- `configs/config.yml` — declarative NeMo Guardrails config (rails, entities, thresholds)

**PII Detection:**
- English: Presidio + spaCy en_core_web_lg
- Russian: regex (ИНН/SNILS/Паспорт/Телефон) — работает без LLM, без внешних зависимостей

**Injection Detection:**
- Primary: NeMo Guardrails rails (если LLM доступен)
- Fallback: pattern matching (regex) — всегда доступен

**Structured Logging:**
- FileSystem adapter: `./logs/guard-traces.jsonl`
- OpenTelemetry adapter: OTLP endpoint (настраивается через config.yml)

```mermaid
flowchart TD
    A[Client / CI] -->|HTTP POST /check| B[FastAPI Server]
    B --> C[PII Detector]
    B --> D[Injection Filter]
    C -->|Presidio + regex| C1[(RU-PII patterns)]
    C -->|Presidio + spaCy| C2[(EN-PII patterns)]
    D -->|NeMo Guardrails| D1[LLM rails]
    D -->|Fallback| D2[Pattern matching]
    B --> E[Trace Writer]
    E -->|JSONL| E1[./logs/guard-traces.jsonl]
    E -->|OTLP| E2[otel-collector]
    B --> F[Config Loader]
    F -->|YAML| F1[configs/config.yml]
    style A fill:#fff2cc,stroke:#ffcc00
    style B fill:#ccffcc,stroke:#00cc00
    style E2 fill:#ccffff,stroke:#00cccc
```

### Потоки данных
```mermaid
sequenceDiagram
    participant C as Client
    participant S as FastAPI
    participant P as PII Detector
    participant I as Injection Filter
    participant T as Trace Writer
    participant L as LLM (GigaChat)

    C->>S: POST /check {prompt, response, mode}
    S->>P: detect_pii(prompt)
    P->>P: regex/Presidio scan
    P-->>S: redacted_prompt, pii_entities
    S->>P: detect_pii(response)
    P->>P: regex/Presidio scan
    P-->>S: redacted_response, pii_entities

    S->>I: check_injection(redacted_prompt, redacted_response)
    alt NeMo Guardrails available
        I->>L: Guardrails.check()
        L-->>I: triggered_rails
        I-->>S: injection_blocked=true
    else Fallback
        I->>I: pattern matching
        I-->>S: injection_blocked=true/false
    end

    S->>T: write_trace({event, trace_id, pii_entities, injection_blocked})
    T->>T: append JSONL / send OTLP
    T-->>S: done

    S-->>C: {compliance_passed, pii_redacted, injection_blocked, pii_details}
```

### Технологический стек
| Слой | Технология | Обоснование |
|---|---|---|
| HTTP-сервер | Python FastAPI | Production-ready, async, auto OpenAPI |
| PII Detection | Presidio + regex | 100+ сущностей + RU-PII (ИНН/SNILS) |
| Injection Filter | NeMo Guardrails | Rails-based, declarative config |
| Logging | JSONL + OTel | FileSystem для dev, OTLP для prod |
| Metrics | Prometheus | RED-метрики, Grafana dashboard |
| Traces | OpenTelemetry → Tempo | W3C traceparent, сквозная корреляция |
| Визуализация | Grafana | Unified logs/metrics/traces |
| Тесты | pytest | Standard для Python |
| Контейнеризация | Docker | Reproducible builds |

### Точки инструментирования (NEW)
> Заполняется на основе Observability Contract из spec.md.

| Сигнал | Где создаётся | Тип | Auto/Manual | Атрибуты | Экспорт |
|--------|--------------|-----|-------------|----------|---------|
| `http_server_request_duration_seconds` | FastAPI middleware (uvicorn) | metric (histogram) | auto | `http.method`, `http.route`, `http.status_code`, `trace_id` | prometheus |
| `http_server_requests_total` | FastAPI middleware (uvicorn) | metric (counter) | auto | `http.method`, `http.route`, `http.status_code` | prometheus |
| `guard_pii_detected_total` | `server/pii_detector.py` | metric (counter) | manual | `pii_entities` | prometheus |
| `guard_injection_blocked_total` | `server/app.py::run_guard_check()` | metric (counter) | manual | `injection_engine` | prometheus |
| `guard.check.completed` | `server/app.py::run_guard_check()` | log (structured) | manual | `trace_id`, `prompt.length`, `pii.count`, `injection.blocked`, `compliance_passed` | loki |
| `guard.check.started` | `server/app.py::check()` | log (structured) | manual | `trace_id`, `prompt.length` | loki |
| `security.pii.redacted` | `server/pii_detector.py::detect_pii()` | log (audit) | manual | `trace_id`, `pii_entities`, `field.name` | loki |
| `security.injection.detected` | `server/app.py::run_guard_check()` | log (audit) | manual | `trace_id`, `injection_engine`, `signals` | loki |
| `guard.check` | `server/app.py::check()` | span | manual | `prompt.length`, `pii.count`, `injection.blocked`, `trace_id` | tempo |

### Проброс корреляции (NEW)
- **W3C `traceparent`:**
  - Клиент передаёт `traceparent` в HTTP-заголовке
  - FastAPI middleware извлекает `trace_id` из `traceparent`
  - `trace_id` пробрасывается в каждый лог, спан и `ErrorResponse`
  - При отсутствии `traceparent` — генерируется новый UUID v4

- **X-Request-ID:**
  - Используется как fallback, если `traceparent` не передан
  - Генерируется на уровне FastAPI middleware

- **Service A → Service B:**
  - `traceparent` автоматически пробрасывается через `httpx`/`aiohttp` при вызове внешних сервисов (GigaChat API)
  - Middleware добавляет `traceparent` в исходящие заголовки

- **Async (очереди / LLM):**
  - При вызове GigaChat API — `traceparent` добавляется в заголовок запроса
  - Ответ LLM не содержит `trace_id`, но span `guard.llm_call` связывается с parent span через `trace_id`

## Risks / Trade-offs
- **Риск:** regex-детекторы RU-PII дают ложные срабатывания → **Митигация:** score_threshold 0.6 + валидация checksum (ИНН/SNILS)
- **Риск:** Recall EN < 90% без LLM → **Митигация:** pattern matching — fallback, LLM-based detection — production target
- **Риск:** PII в телеметрии → **Митигация:** redaction до записи в логи (OBS-C-04), все PII-сигналы помечены `pii: true`
- **Trade-off:** NeMo Guardrails требует LLM для полной функциональности → **Митигация:** fallback на pattern matching, LLM — опционально
- **Trade-off:** Regex vs regex+Presidio для RU-PII → **Митигация:** regex для MVP, presidio-ru-recognizers — next iteration

## Migration Plan
1. Включить guard в shadow-mode (только логирование)
2. Включить blocking для PII-leak
3. Включить blocking для injection (pattern matching)
4. Подключить GigaChat API для LLM-based injection detection
5. Настроить Prometheus + Grafana dashboards
6. Настроить OpenTelemetry → Tempo для трейсинга

## Open Questions
- [ ] Требуется ли on-prem LLM для injection detection (данные не уходят во внешний сервис)
- [ ] Rate limiting на `/check` — какие пороги?
- [ ] Аутентификация на `/check` — JWT? mTLS? IP whitelist?
