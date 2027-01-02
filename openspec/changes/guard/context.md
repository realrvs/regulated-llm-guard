# Context
## Feature
- **feature:** guard
- **domain:** guard
- **description:** Runtime AI-governance guard: PII-redaction, prompt-injection filter, structured logging, audit under 152-ФЗ.

## Threat Model
- **Методология:** STRIDE + OWASP LLM (комбинированно)
- **Обоснование:** ai непусто + PII/регуляторика → гибридная архитектура: LLM-компоненты внутри классической HTTP-архитектуры
- **Ключевые угрозы:**
  - TM-001 (Risk 20, Critical) — Prompt Injection → LLM
  - TM-002 (Risk 20, Critical) — PII Disclosure → LLM
  - TM-007 (Risk 16, High) — PII in Telemetry
  - TM-004 (Risk 16, High) — Indirect Injection (RAG)
  - TM-003 (Risk 12, Medium) — Audit Log Tampering

## Принятые ADR
- ADR-001: PII redaction — Presidio + regex (Accepted) — связан с TM-002
- ADR-002: Injection detection — NeMo Guardrails + pattern matching (Accepted) — связан с TM-001
- ADR-003: HTTP-сервис — FastAPI Python (Accepted)
- ADR-004: Observability stack — Prometheus + Grafana + Loki + Tempo (Accepted)

## Согласованные endpoints
- `POST /check` — проверка пары prompt/response
- `GET /policy` — текущая политика
- `GET /report` — экспорт отчёта
- `GET /health` — health check

## Observability
- **Инвариант:** OBS-C-01…06 (required)
- **Стек (stack):**
  - backend_logs: loki
  - backend_metrics: prometheus
  - backend_traces: tempo
  - collector: otel-collector
  - visualization: grafana
- **SLO:** latency p95 ≤ 500ms, availability ≥ 99%, error rate ≤ 1%
- **Ключевые сигналы:** guard.check.started/completed, security.pii.redacted, security.injection.detected, RED metrics, guard.check span
- **Redaction policy:** PII redaction до записи в логи и отправки в LLM; все PII-сигналы помечены `pii: true`
- **Корреляция:** W3C `traceparent` через все HTTP-вызовы, `trace_id` в каждом логе и ErrorResponse

## Открытые вопросы
- [ ] Требуется ли on-prem LLM для injection detection (данные не уходят во внешний сервис)
- [ ] Rate limiting на `/check` — какие пороги?
- [ ] Аутентификация на `/check` — JWT? mTLS? IP whitelist?

## Пропущенные артефакты
(пока нет)

## Traceability Matrix (INCREMENTAL)
| ID | Тип | Spec § | TM § | ADR | API | Task IDs | Test IDs | Verify | OBS-C |
|----|-----|--------|------|-----|-----|----------|----------|--------|-------|
| FR-001 | FR | spec.md#fr-001 | — | — | — | — | — | — | — |
| FR-002 | FR | spec.md#fr-002 | — | — | — | — | — | — | — |
| FR-003 | FR | spec.md#fr-003 | — | — | — | — | — | — | — |
| FR-004 | FR | spec.md#fr-004 | — | — | — | — | — | — | — |
| FR-005 | FR | spec.md#fr-005 | — | — | — | — | — | — | — |
| NFR-001 | NFR | spec.md#nfr-001 | — | — | — | — | — | — | — |
| NFR-002 | NFR | spec.md#nfr-002 | — | — | — | — | — | — | — |
| NFR-003 | NFR | spec.md#nfr-003 | — | — | — | — | — | — | — |
| NFR-004 | NFR | spec.md#nfr-004 | — | — | — | — | — | — | — |
| NFR-SEC-001 | NFR-SEC | spec.md#nfr-sec-001 | TM-002, TM-006 | ADR-001 | — | — | — | Security test | — |
| NFR-SEC-002 | NFR-SEC | spec.md#nfr-sec-002 | TM-001, TM-004, TM-005 | ADR-002 | — | — | — | Security test | — |
| NFR-SEC-003 | NFR-SEC | spec.md#nfr-sec-003 | TM-003 | — | — | — | — | Security test | — |
| NFR-SEC-004 | NFR-SEC | spec.md#nfr-sec-004 | TM-004 | — | — | — | — | Security test | — |
| NFR-SEC-005 | NFR-SEC | spec.md#nfr-sec-005 | TM-005 | — | — | — | — | Security test | — |
| NFR-SEC-006 | NFR-SEC | spec.md#nfr-sec-006 | TM-002 | ADR-001 | — | — | — | Security test | — |
| NFR-OBS-001 | NFR-OBS | spec.md#nfr-obs-001 | — | ADR-004 | — | — | — | SLO + signal | OBS-C-01 |
| NFR-OBS-002 | NFR-OBS | spec.md#nfr-obs-002 | — | ADR-004 | — | — | — | SLO + signal | OBS-C-02 |
| NFR-OBS-003 | NFR-OBS | spec.md#nfr-obs-003 | — | ADR-004 | — | — | — | SLO + signal | OBS-C-01,02 |
| NFR-OBS-004 | NFR-OBS | spec.md#nfr-obs-004 | — | ADR-001, ADR-004 | — | — | — | SLO + signal | OBS-C-04 |
| NFR-OBS-005 | NFR-OBS | spec.md#nfr-obs-005 | — | ADR-004 | — | — | — | SLO + signal | OBS-C-03 |
| TM-001 | TM | — | threat-model.md#tm-001 | ADR-002 | — | — | — | — | — |
| TM-002 | TM | — | threat-model.md#tm-002 | ADR-001 | — | — | — | — | — |
| TM-003 | TM | — | threat-model.md#tm-003 | — | — | — | — | — | — |
| TM-004 | TM | — | threat-model.md#tm-004 | ADR-002 | — | — | — | — | — |
| TM-005 | TM | — | threat-model.md#tm-005 | ADR-002 | — | — | — | — | — |
| TM-006 | TM | — | threat-model.md#tm-006 | ADR-001 | — | — | — | — | — |
| TM-007 | TM | — | threat-model.md#tm-007 | ADR-001, ADR-004 | — | — | — | — | — |
| TM-008 | TM | — | threat-model.md#tm-008 | — | — | — | — | — | — |
