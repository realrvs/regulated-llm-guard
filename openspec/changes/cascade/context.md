# Context
## Threat Model
- **Методология:** STRIDE + OWASP LLM (комбинированно)
- **Обоснование:** ai непусто + PII/регуляторика → гибридная архитектура: LLM-компоненты внутри классической HTTP-архитектуры
- **Ключевые угрозы:**
  - TM-001 (Critical, Prompt Injection)
  - TM-002 (Critical, PII Disclosure)
  - TM-004 (High, Indirect Injection)
  - TM-006 (High, Tool Output Poisoning)
  - TM-007 (High, PII in Telemetry)
  - TM-009 (High, L3 Timeout Exploitation)

## Принятые ADR
- ADR-001: Cascade Architecture — Hybrid (Parallel PII+L1, Sequential L1→L2→L3) (Accepted) — связан с TM-001, TM-003
- ADR-002: Prompt Guard 2 — Local Deployment (Accepted) — связан с TM-008, NFR-SEC-002
- ADR-003: Redaction Point — Before L2 (Accepted) — связан с TM-002, TM-007
- ADR-004: Tool Surface Guard — Schema Validation + Sanitization (Accepted) — связан с TM-004, TM-006
- ADR-005: L3 Timeout and Fallback — 5s timeout, fallback на L2 result (НЕ clear) (Accepted) — связан с TM-001, TM-003, TM-009

## Согласованные endpoints
- `POST /check` — проверка пары prompt/response с cascade фильтрацией
- `GET /policy` — текущая политика и cascade config
- `GET /health` — health check со статусом cascade levels

## Открытые вопросы
- [x] Prompt Guard 2: локальный деплой vs API-вызов — **Решено:** локальный деплой (ADR-002)
- [x] L3 timeout: какой таймаут — **Решено:** 5s, fallback на L2 result (ADR-005)
- [x] Tool Surface Guard: какие инструменты — **Решено:** REST, GraphQL, gRPC (ADR-004)
- [x] Calibration set: откуда взять данные — **Решено:** см. design.md § Calibration Set Methodology
  - 100–150 реальных запросов из `lmarena/ruarena-user-preference-7k`
  - 50–80 инструкций из `d0rj/ru-instruct`, `OpenAssistant/oasst2`, `dim/ru_instruct_gpt4`, `IlyaGusev/saiga_scored`
  - 30–50 сложных негативных примеров по методологии `3nesdeniz/guardrail-hard-negatives`
  - Итого: 180–280 примеров, разделённые на calibration (80%) и test (20%)

## Пропущенные артефакты
(пока нет)

## Traceability Matrix (INCREMENTAL)
| ID | Тип | Spec § | TM § | ADR | API Endpoint | Task IDs | Test IDs | Verify Method |
|----|-----|--------|------|-----|-------------|----------|----------|---------------|
| FR-001 | FR | spec.md#fr-001 | TM-001 | ADR-001 | POST /check | T-003, T-006 | TC-001, TC-002 | Functional test |
| FR-002 | FR | spec.md#fr-002 | TM-001, TM-008 | ADR-002 | POST /check | T-004, T-006 | TC-003, TC-004 | Functional test |
| FR-003 | FR | spec.md#fr-003 | TM-001, TM-003, TM-009 | ADR-005 | POST /check | T-005, T-006, T-009 | TC-005, TC-006 | Functional test |
| FR-004 | FR | spec.md#fr-004 | — | ADR-001 | POST /check | T-007 | TC-007 | Functional test |
| FR-005 | FR | spec.md#fr-005 | TM-004, TM-006 | ADR-004 | POST /check | T-010, T-012 | TC-008, TC-009 | Functional test |
| FR-006 | FR | spec.md#fr-006 | — | — | POST /check | T-018, T-019, T-023 | TC-021, TC-022 | Benchmark |
| FR-007 | FR | spec.md#fr-007 | — | — | CI | T-024 | TC-023 | CI gate |
| FR-008 | FR | spec.md#fr-008 | TM-006 | ADR-004 | POST /check | T-010, T-011 | TC-010 | Functional test |
| FR-009 | FR | spec.md#fr-009 | TM-006 | ADR-004 | POST /check | T-010, T-013 | TC-011 | Functional test |
| FR-010 | FR | spec.md#fr-010 | — | ADR-005 | POST /check | T-008 | TC-012 | Functional test |
| NFR-001 | NFR | spec.md#nfr-001 | — | ADR-001, ADR-005 | POST /check | T-006, T-007, T-009, T-014, T-015, T-016 | TC-013 | Performance test (CPU p95 ≤ 100ms) |
| NFR-002 | NFR | spec.md#nfr-002 | — | — | POST /check | T-014, T-019, T-020, T-021, T-022 | TC-014 | Performance test |
| NFR-003 | NFR | spec.md#nfr-003 | — | — | POST /check | T-014, T-019, T-020, T-021, T-022 | TC-015 | Performance test |
| NFR-004 | NFR | spec.md#nfr-004 | TM-002 | ADR-003 | POST /check | T-010, T-012 | TC-016 | Security test |
| NFR-005 | NFR | spec.md#nfr-005 | — | ADR-001, ADR-002 | POST /check | T-006, T-014, T-022 | TC-024 | Performance test (GPU: 100 req/s, CPU: ~50 req/s) |
| NFR-SEC-001 | NFR-SEC | spec.md#nfr-sec-001 | TM-001 | ADR-001 | POST /check | T-003, T-006, T-021 | TC-017 | Security test |
| NFR-SEC-002 | NFR-SEC | spec.md#nfr-sec-002 | TM-001, TM-008 | ADR-002 | POST /check | T-004, T-006, T-021 | TC-018 | Security test |
| NFR-SEC-003 | NFR-SEC | spec.md#nfr-sec-003 | TM-001, TM-003, TM-009 | ADR-001, ADR-005 | POST /check | T-005, T-006, T-009, T-021 | TC-019 | Security test |
| NFR-SEC-004 | NFR-SEC | spec.md#nfr-sec-004 | TM-002, TM-004, TM-005, TM-006 | ADR-003, ADR-004 | POST /check | T-010, T-012, T-021 | TC-016, TC-020 | Security test |
| NFR-SEC-005 | NFR-SEC | spec.md#nfr-sec-005 | TM-006 | ADR-004 | POST /check | T-010, T-011, T-013, T-021 | TC-010, TC-011 | Security test |
| TM-001 | TM | — | threat-model.md#tm-001 | ADR-001, ADR-002, ADR-005 | — | T-003, T-004, T-005, T-006, T-009 | TC-001, TC-003, TC-005, TC-017, TC-018, TC-019 | Security test |
| TM-002 | TM | — | threat-model.md#tm-002 | ADR-003 | — | T-010, T-012 | TC-016 | Security test |
| TM-003 | TM | — | threat-model.md#tm-003 | ADR-001, ADR-005 | — | T-005, T-006, T-009 | TC-019 | Security test |
| TM-004 | TM | — | threat-model.md#tm-004 | ADR-004 | — | T-010, T-012 | TC-009, TC-020 | Security test |
| TM-005 | TM | — | threat-model.md#tm-005 | ADR-004 | — | T-010, T-012 | TC-020 | Security test |
| TM-006 | TM | — | threat-model.md#tm-006 | ADR-004 | — | T-010, T-011, T-013 | TC-010, TC-011, TC-020 | Security test |
| TM-007 | TM | — | threat-model.md#tm-007 | ADR-003 | — | T-016 | — | Logging test |
| TM-008 | TM | — | threat-model.md#tm-008 | ADR-002 | — | T-002, T-004 | TC-018 | Security test |
| TM-009 | TM | — | threat-model.md#tm-009 | ADR-005 | — | T-005, T-006, T-009 | TC-019 | Security test |
