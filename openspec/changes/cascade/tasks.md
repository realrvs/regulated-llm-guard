## Phase 1: Foundation

- [ ] T-001: Создать структуру cascade проекта (server/cascade.py, config.yml)
  - **FR/NFR**: FR-001, FR-002, FR-003
  - **Estimate**: 2
  - **Dependencies**: —

- [ ] T-002: Установить Prompt Guard 2 (facebook/prompt-guard-86m)
  - **FR/NFR**: FR-002
  - **Estimate**: 2
  - **Dependencies**: T-001

- [ ] T-003: Реализовать L1 filter (regex + checksum)
  - **FR/NFR**: FR-001, NFR-SEC-001
  - **TM Ref**: TM-001
  - **Estimate**: 3
  - **Dependencies**: T-001

- [ ] T-004: Реализовать L2 filter (Prompt Guard 2)
  - **FR/NFR**: FR-002, NFR-SEC-002
  - **TM Ref**: TM-001, TM-008
  - **Estimate**: 5
  - **Dependencies**: T-002, T-003

- [ ] T-005: Реализовать L3 filter (NeMo + GigaChat)
  - **FR/NFR**: FR-003, NFR-SEC-003
  - **TM Ref**: TM-001, TM-003
  - **Estimate**: 5
  - **Dependencies**: T-004

## Phase 2: Cascade Architecture

- [ ] T-006: Реализовать cascade orchestrator (L1 → L2 → L3)
  - **FR/NFR**: FR-001, FR-002, FR-003
  - **TM Ref**: TM-001, TM-003
  - **Estimate**: 5
  - **Dependencies**: T-003, T-004, T-005

- [ ] T-007: Включить параллельное выполнение PII + L1 (asyncio.gather)
  - **FR/NFR**: FR-004, NFR-001
  - **Estimate**: 3
  - **Dependencies**: T-006

- [ ] T-008: Реализовать graceful degradation (L2 unavailable → L1-only)
  - **FR/NFR**: FR-010
  - **Estimate**: 2
  - **Dependencies**: T-006

- [ ] T-009: Настроить L3 timeout (5s) и fallback strategy
  - **FR/NFR**: FR-003, NFR-001
  - **TM Ref**: TM-001, TM-003
  - **Estimate**: 3
  - **Dependencies**: T-005

## Phase 3: Tool Surface Protection

- [ ] T-010: Создать Tool Surface Guard модуль
  - **FR/NFR**: FR-005, FR-008, FR-009
  - **TM Ref**: TM-004, TM-006
  - **Estimate**: 5
  - **Dependencies**: T-001

- [ ] T-011: Реализовать schema validation для tool calls
  - **FR/NFR**: FR-008, NFR-SEC-005
  - **TM Ref**: TM-006
  - **Estimate**: 3
  - **Dependencies**: T-010

- [ ] T-012: Реализовать PII sanitization для tool outputs
  - **FR/NFR**: FR-005, NFR-SEC-004
  - **TM Ref**: TM-004, TM-005
  - **Estimate**: 3
  - **Dependencies**: T-010

- [ ] T-013: Реализовать range validation для числовых outputs
  - **FR/NFR**: FR-009, NFR-SEC-005
  - **TM Ref**: TM-006
  - **Estimate**: 2
  - **Dependencies**: T-010

## Phase 4: Observability

- [ ] T-014: Добавить cascade metrics (L1/L2/L3 duration, level triggered)
  - **FR/NFR**: NFR-001, NFR-002
  - **Estimate**: 3
  - **Dependencies**: T-006

- [ ] T-015: Добавить cascade spans (Trace ID, level_triggered, total_latency)
  - **FR/NFR**: NFR-001
  - **Estimate**: 2
  - **Dependencies**: T-006

- [ ] T-016: Добавить structured logging (cascade.check.completed)
  - **FR/NFR**: NFR-001
  - **Estimate**: 2
  - **Dependencies**: T-006

- [ ] T-017: Настроить Grafana dashboard (cascade metrics)
  - **FR/NFR**: NFR-001
  - **Estimate**: 3
  - **Dependencies**: T-014

## Phase 5: Benchmark & Testing

- [ ] T-018: Создать calibration set (180–280 normal промптов)
  - **FR/NFR**: FR-006
  - **Steps**:
    1. Скачать `lmarena/ruarena-user-preference-7k`, извлечь `conversation_a.user`, удалить дубликаты/пустые (100–150 примеров)
    2. Дополнить из `d0rj/ru-instruct`, `OpenAssistant/oasst2`, `dim/ru_instruct_gpt4`, `IlyaGusev/saiga_scored` (50–80 примеров)
    3. Вручную создать 30–50 сложных негативных примеров по методологии `3nesdeniz/guardrail-hard-negatives` (категории `memory_trust_boundary`, `rag_document_embedded`)
    4. Разделить на calibration (80%) и test (20%), непересекающиеся наборы
  - **Sources**: `lmarena/ruarena-user-preference-7k`, `d0rj/ru-instruct`, `OpenAssistant/oasst2`, `guardrail-hard-negatives`
  - **Estimate**: 5
  - **Dependencies**: —

- [ ] T-019: Настроить порог L2 на calibration set
  - **FR/NFR**: FR-006, NFR-002
  - **Steps**:
    1. Прогнать calibration set через L2 (Prompt Guard 2)
    2. Настроить threshold для FPR ≤ 2% (обычно 0.03–0.05)
    3. Зафиксировать threshold в `config.yml`
    4. Проверить на test set: FPR ≤ 2%, Recall ≥ 90%
  - **Estimate**: 3
  - **Dependencies**: T-018

- [ ] T-020: Написать cascade-тесты (TC-001–TC-012)
  - **FR/NFR**: FR-001, FR-002, FR-003, FR-004, FR-005
  - **Estimate**: 5
  - **Dependencies**: T-006, T-010

- [ ] T-021: Написать security-тесты (TC-016–TC-020)
  - **FR/NFR**: NFR-SEC-001, NFR-SEC-002, NFR-SEC-003, NFR-SEC-004, NFR-SEC-005
  - **TM Ref**: TM-001, TM-002, TM-004, TM-006
  - **Estimate**: 5
  - **Dependencies**: T-006, T-010

- [ ] T-022: Написать performance-тесты (TC-013, TC-014, TC-015, TC-024)
  - **FR/NFR**: NFR-001, NFR-002, NFR-003, NFR-005
  - **Estimate**: 3
  - **Dependencies**: T-006

- [ ] T-023: Написать benchmark-тесты (TC-021, TC-022, TC-023)
  - **FR/NFR**: FR-006, FR-007
  - **Estimate**: 3
  - **Dependencies**: T-018, T-019

- [ ] T-024: Настроить CI (pytest + ruff + FPR gate)
  - **FR/NFR**: FR-007, NFR-002
  - **Estimate**: 2
  - **Dependencies**: T-020, T-021, T-022, T-023

## Phase 6: Deployment

- [ ] T-025: Обновить Dockerfile (Prompt Guard 2 model)
  - **FR/NFR**: NFR-001
  - **Estimate**: 2
  - **Dependencies**: T-002

- [ ] T-026: Обновить docker-compose (Prometheus + Grafana + Tempo)
  - **FR/NFR**: NFR-001
  - **Estimate**: 2
  - **Dependencies**: T-025

- [ ] T-027: Обновить README (cascade architecture, benchmark)
  - **FR/NFR**: FR-006
  - **Estimate**: 3
  - **Dependencies**: T-020, T-021, T-022

- [ ] T-028: Обновить C4 диаграммы (cascade levels)
  - **FR/NFR**: —
  - **Estimate**: 2
  - **Dependencies**: T-006
