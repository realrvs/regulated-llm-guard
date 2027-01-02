## Phase 1: Foundation

- [ ] T-001: Создать структуру Python-проекта (pyproject.toml, requirements.txt)
  - **FR/NFR**: —
  - **Estimate**: 2
  - **Dependencies**: —

- [ ] T-002: Установить NeMo Guardrails + Presidio + presidio-ru-recognizers
  - **FR/NFR**: FR-001, NFR-004
  - **Estimate**: 2
  - **Dependencies**: T-001

- [ ] T-003: Скачать spaCy модели (en_core_web_lg, ru_core_news_sm)
  - **FR/NFR**: NFR-004
  - **Estimate**: 1
  - **Dependencies**: T-002

- [ ] T-004: Создать PII Detector модуль (server/pii_detector.py)
  - **FR/NFR**: FR-001, NFR-004
  - **TM Ref**: TM-002, TM-006
  - **Estimate**: 5
  - **Dependencies**: T-002

- [ ] T-005: Реализовать regex-детекторы RU-PII (ИНН/SNILS/Паспорт/Телефон)
  - **FR/NFR**: FR-001, NFR-004
  - **TM Ref**: TM-002
  - **Estimate**: 3
  - **Dependencies**: T-004

- [ ] T-006: Реализовать Presidio-детектор для EN-PII
  - **FR/NFR**: FR-001, NFR-004
  - **Estimate**: 3
  - **Dependencies**: T-004

- [ ] T-007: Создать NeMo Guardrails config (configs/config.yml)
  - **FR/NFR**: FR-002
  - **TM Ref**: TM-001
  - **Estimate**: 2
  - **Dependencies**: T-002

- [ ] T-008: Реализовать FastAPI сервер (server/app.py)
  - **FR/NFR**: FR-005
  - **Estimate**: 5
  - **Dependencies**: T-004, T-007

- [ ] T-009: Реализовать endpoint POST /check
  - **FR/NFR**: FR-001, FR-002, FR-003
  - **TM Ref**: TM-001, TM-002
  - **Estimate**: 5
  - **Dependencies**: T-004, T-007, T-008

- [ ] T-010: Реализовать endpoint GET /policy
  - **FR/NFR**: FR-005
  - **Estimate**: 2
  - **Dependencies**: T-008

- [ ] T-011: Реализовать endpoint GET /report
  - **FR/NFR**: FR-005
  - **Estimate**: 2
  - **Dependencies**: T-008

- [ ] T-012: Реализовать endpoint GET /health
  - **FR/NFR**: FR-005
  - **Estimate**: 1
  - **Dependencies**: T-008

## Phase 2: Observability

- [ ] T-013: Настроить structured logging (JSONL FileSystem adapter)
  - **FR/NFR**: FR-004, NFR-OBS-001, NFR-OBS-002
  - **OBS Ref**: OBS-C-01, OBS-C-02
  - **Estimate**: 3
  - **Dependencies**: T-008

- [ ] T-014: Настроить Prometheus metrics (RED-метрики)
  - **FR/NFR**: NFR-OBS-001
  - **OBS Ref**: OBS-C-01
  - **Estimate**: 3
  - **Dependencies**: T-008

- [ ] T-015: Настроить OpenTelemetry tracing (Tempo exporter)
  - **FR/NFR**: NFR-OBS-003
  - **OBS Ref**: OBS-C-01, OBS-C-02
  - **Estimate**: 3
  - **Dependencies**: T-008

- [ ] T-016: Реализовать W3C traceparent correlation
  - **FR/NFR**: NFR-OBS-002
  - **OBS Ref**: OBS-C-02
  - **Estimate**: 2
  - **Dependencies**: T-013, T-015

- [ ] T-017: Реализовать PII redaction в телеметрии (no raw PII in logs)
  - **FR/NFR**: NFR-OBS-004
  - **TM Ref**: TM-007
  - **OBS Ref**: OBS-C-04
  - **Estimate**: 2
  - **Dependencies**: T-013, T-004

- [ ] T-018: Настроить Grafana dashboards (RED + business metrics)
  - **FR/NFR**: NFR-OBS-005
  - **OBS Ref**: OBS-C-03
  - **Estimate**: 3
  - **Dependencies**: T-014

## Phase 3: Security

- [ ] T-019: Реализовать pattern matching fallback для injection detection
  - **FR/NFR**: FR-002, NFR-SEC-002
  - **TM Ref**: TM-001, TM-004, TM-005
  - **Estimate**: 3
  - **Dependencies**: T-008

- [ ] T-020: Реализовать shadow/blocking modes
  - **FR/NFR**: FR-003
  - **Estimate**: 2
  - **Dependencies**: T-009

- [ ] T-021: Реализовать PII-leak protection (redaction before LLM)
  - **FR/NFR**: NFR-SEC-001, NFR-SEC-006
  - **TM Ref**: TM-002, TM-006
  - **Estimate**: 3
  - **Dependencies**: T-004

- [ ] T-022: Реализовать indirect injection detection (RAG context)
  - **FR/NFR**: NFR-SEC-004
  - **TM Ref**: TM-004
  - **Estimate**: 3
  - **Dependencies**: T-019

- [ ] T-023: Реализовать multi-turn protection
  - **FR/NFR**: NFR-SEC-005
  - **TM Ref**: TM-005
  - **Estimate**: 2
  - **Dependencies**: T-019

- [ ] T-024: Настроить audit log retention (90 days)
  - **FR/NFR**: NFR-SEC-003
  - **TM Ref**: TM-003
  - **Estimate**: 2
  - **Dependencies**: T-013

## Phase 4: Testing

- [ ] T-025: Настроить pytest + ruff linting
  - **FR/NFR**: NFR-001, NFR-002
  - **Estimate**: 2
  - **Dependencies**: T-001

- [ ] T-026: Написать endpoint-тесты (TC-001–TC-010)
  - **FR/NFR**: FR-001, FR-002, FR-003, FR-005
  - **Estimate**: 5
  - **Dependencies**: T-009

- [ ] T-027: Написать security-тесты (TC-013–TC-015)
  - **FR/NFR**: NFR-SEC-001, NFR-SEC-002, NFR-SEC-004, NFR-SEC-005, NFR-SEC-006
  - **TM Ref**: TM-001, TM-002, TM-004, TM-005, TM-006, TM-007
  - **Estimate**: 5
  - **Dependencies**: T-019, T-021

- [ ] T-028: Написать observability-тесты (TC-017–TC-021)
  - **FR/NFR**: NFR-OBS-001, NFR-OBS-002, NFR-OBS-003, NFR-OBS-004, NFR-OBS-005
  - **OBS Ref**: OBS-C-01, OBS-C-02, OBS-C-03, OBS-C-04
  - **Estimate**: 5
  - **Dependencies**: T-013, T-014, T-015, T-017

- [ ] T-029: Написать benchmark-тесты (TC-022–TC-024)
  - **FR/NFR**: FR-001, FR-002
  - **Estimate**: 3
  - **Dependencies**: T-019

- [ ] T-030: Написать performance-тесты (TC-011–TC-012)
  - **FR/NFR**: NFR-001, NFR-002
  - **Estimate**: 3
  - **Dependencies**: T-009

- [ ] T-031: Настроить CI (GitHub Actions: pytest + ruff)
  - **FR/NFR**: NFR-003
  - **Estimate**: 2
  - **Dependencies**: T-025

## Phase 5: Deployment

- [ ] T-032: Создать Dockerfile (Python-based)
  - **FR/NFR**: NFR-003
  - **Estimate**: 2
  - **Dependencies**: T-008

- [ ] T-033: Настроить docker-compose (ports, volumes, env)
  - **FR/NFR**: NFR-003
  - **Estimate**: 2
  - **Dependencies**: T-032

- [ ] T-034: Обновить README (архитектура, quick start, benchmark)
  - **FR/NFR**: FR-005
  - **Estimate**: 3
  - **Dependencies**: T-008

- [ ] T-035: Обновить C4 диаграммы (Context, Container, Component)
  - **FR/NFR**: —
  - **Estimate**: 2
  - **Dependencies**: T-008

- [ ] T-036: Настроить Prometheus + Grafana (docker-compose)
  - **FR/NFR**: NFR-OBS-001, NFR-OBS-005
  - **OBS Ref**: OBS-C-01, OBS-C-03
  - **Estimate**: 3
  - **Dependencies**: T-014, T-018

- [ ] T-037: Настроить OpenTelemetry Collector (docker-compose)
  - **FR/NFR**: NFR-OBS-003
  - **OBS Ref**: OBS-C-01, OBS-C-02
  - **Estimate**: 3
  - **Dependencies**: T-015
