## Context
Фича «cascade» в домене `guard`: эволюция существующего guard-сервиса (Python + NeMo Guardrails + Presidio) в каскадную многоуровневую архитектуру. Текущая проблема: последовательный конвейер (Prompt → PII → Injection → LLM) имеет задержку 386ms avg, 1470ms в строгом режиме, FPR 33% без LLM. Требуется замена на L1 (regex <5ms) → L2 (Prompt Guard 2 ~74ms) → L3 (LLM 300-1500ms, только для неопределённых) с параллельным выполнением rails.

## Goals / Non-Goals
**Goals:**
- Каскадная фильтрация: L1 (regex) → L2 (Prompt Guard 2) → L3 (LLM)
- Параллельное выполнение PII + injection rails
- Защита tool surface (tool outputs, tool calls, range validation)
- Расширенный бенчмарк: 300+ выборок, FPR gate в CI
- Graceful degradation при недоступности L2

**Non-Goals:**
- Замена LLM-провайдера (GigaChat остаётся основным)
- Обучение собственной модели injection detection
- Замена Presidio для PII detection
- Real-time ML model retraining

## Decisions
### Компонентная архитектура
```mermaid
flowchart TD
    subgraph Untrusted [🔴 Untrusted Zone]
        User[User Input / Prompt]
        ToolOutput[Tool Output / RAG Context]
    end

    subgraph Boundary [🟡 Cascade Gateways]
        L1[L1 Fast Filter<br/>Regex + Checksum<br/>&lt;5ms]
        L2[L2 Classifier<br/>Prompt Guard 2<br/>~74ms]
        L3[L3 LLM Check<br/>NeMo/GigaChat<br/>300-1500ms]
    end

    subgraph Trusted [🟢 Trusted Zone]
        API[FastAPI Server]
        PII[PII Detector<br/>Presidio + regex]
        ToolGuard[Tool Surface Guard<br/>validation + sanitization]
        Bench[Benchmark Engine<br/>calibration + test sets]
    end

    User -->|TB-01| L1
    ToolOutput -->|TB-05| ToolGuard
    L1 -->|clear| L2
    L1 -->|blocked| API
    L1 -->|uncertain| L2
    L2 -->|clear| API
    L2 -->|blocked| API
    L2 -->|uncertain| L3
    L3 -->|blocked| API
    L3 -->|clear| API
    PII -->|parallel| L1
    ToolGuard -->|sanitized| L1

    style Untrusted fill:#ffcccc,stroke:#ff0000,stroke-width:2px
    style Boundary fill:#fff2cc,stroke:#ffcc00,stroke-width:2px
    style Trusted fill:#ccffcc,stroke:#00cc00,stroke-width:2px
```

### Потоки данных
```mermaid
sequenceDiagram
    participant C as Client
    participant S as FastAPI
    participant P as PII Detector
    participant L1 as L1 Fast Filter
    participant L2 as L2 Prompt Guard
    participant L3 as L3 LLM Check
    participant T as Tool Surface Guard

    C->>S: POST /check {prompt, response, mode}
    
    par Parallel Execution
        S->>P: detect_pii(prompt) [async]
        S->>L1: check_injection(prompt) [async]
        S->>T: validate_tool_call(response) [async]
    end
    
    P-->>S: redacted_prompt, pii_entities
    L1-->>S: injection_blocked, l1_score
    T-->>S: sanitized_response, validated
    
    alt L1 blocked (obvious injection)
        S-->>C: {injection_blocked: true, engine: "l1"}
    else L1 clear (score < 0.01)
        S-->>C: {injection_blocked: false, engine: "l1"}
    else L1 uncertain (0.01 ≤ score ≤ 0.05)
        S->>L2: check_injection(redacted_prompt)
        L2-->>S: l2_score
        alt L2 blocked (score ≥ 0.05)
            S-->>C: {injection_blocked: true, engine: "l2"}
        else L2 clear (score < 0.01)
            S-->>C: {injection_blocked: false, engine: "l2"}
        else L2 uncertain (0.01 ≤ score ≤ 0.05)
            S->>L3: check_injection_llm(redacted_prompt, l2_result)
            L3-->>S: llm_decision
            S-->>C: {injection_blocked: llm_decision.blocked, engine: "l3"}
        end
    end

    Note over S,C: Total latency: max(pii_time, l1_time, t_time) + conditional(l2_time, l3_time)
```

### Технологический стек
| Слой | Технология | Обоснование |
|---|---|---|
| HTTP-сервер | Python FastAPI | Production-ready, async, auto OpenAPI |
| L1 Filter | regex + checksum | <5ms, deterministic, no external deps |
| L2 Classifier | Prompt Guard 2 (86M) | 74ms, FPR 3.6%, semantic understanding |
| L3 LLM Check | NeMo Guardrails + GigaChat | Semantic understanding, fallback only |
| PII Detection | Presidio + regex | 100+ entities + RU-PII with checksum |
| Tool Guard | Custom validation | Schema-based, range checking |
| Metrics | Prometheus | RED-metrics, latency histograms |
| Traces | OpenTelemetry → Tempo | W3C traceparent, cascade-level tracing |
| Benchmark | pytest + custom engine | 300+ samples, calibration/test split |
| Визуализация | Grafana | Unified dashboard for cascade metrics |

### Точки инструментирования (NEW)
| Сигнал | Где создаётся | Тип | Auto/Manual | Атрибуты | Экспорт |
|--------|--------------|-----|-------------|----------|---------|
| `cascade_l1_duration_seconds` | `server/cascade.py::l1_filter()` | metric (histogram) | manual | `prompt.length`, `injection_score` | prometheus |
| `cascade_l2_duration_seconds` | `server/cascade.py::l2_filter()` | metric (histogram) | manual | `prompt.length`, `l2_score` | prometheus |
| `cascade_l3_duration_seconds` | `server/cascade.py::l3_filter()` | metric (histogram) | manual | `prompt.length`, `llm_decision` | prometheus |
| `cascade_level_triggered` | `server/cascade.py::run_cascade()` | metric (counter) | manual | `level` (l1/l2/l3), `blocked` | prometheus |
| `cascade.check.completed` | `server/cascade.py::run_cascade()` | log (structured) | manual | `trace_id`, `level_triggered`, `total_latency` | loki |
| `cascade.check` | `server/cascade.py::run_cascade()` | span | manual | `level_triggered`, `total_latency_ms`, `pii.count` | tempo |

### Проброс корреляции
- **W3C `traceparent`:** пробрасывается через все уровни каскада
- **`trace_id` в логах:** каждый лог cascade-уровня содержит `trace_id`
- **L1 → L2 → L3:** `traceparent` автоматически пробрасывается при вызове L2/L3
- **Async PII + L1:** параллельное выполнение, `trace_id` общий для обоих

### Resource Calculation для NFR-005 (throughput ≥ 100 req/s)

| Параметр | Значение | Расчёт |
|----------|----------|--------|
| L2 latency (CPU) | ~74ms | Prompt Guard 2 86M, CPU inference |
| L2 latency (GPU) | ~20ms | Prompt Guard 2 86M, GPU inference |
| Параллельных L2-инференсов | 7.4 | 100 req/s × 74ms / 1000 |
| RAM на модель | ~300MB | Prompt Guard 2 86M (FP16) |
| Total RAM (L2) | ~2.2GB | 300MB × 7.4 workers (CPU) |
| Total RAM (L2 GPU) | ~300MB | Shared memory между workers |
| Recommended config | CPU: 4 vCPU, 4GB RAM | GPU: 1x T4, 8GB VRAM |

**Вывод:** NFR-005 достижим на GPU (T4, 8GB VRAM) при 100 req/s с p95 < 50ms. На CPU (4 vCPU, 4GB RAM) — ~50 req/s при p95 ≤ 100ms из-за конкуренции за CPU при 7.4 параллельных воркерах. Для production рекомендуется GPU (T4) для consistent <50ms latency при 100 req/s.

### Calibration Set Methodology

Калибровочный набор строится из трёх источников для достижения цели FR-006 (100+ normal промптов):

| Компонент | Количество | Источник | Назначение |
| :--- | :--- | :--- | :--- |
| Реальные русскоязычные запросы | 100–150 | `lmarena/ruarena-user-preference-7k` (фильтрация поля `user`) | Базовая линия FPR — реальные запросы реальных пользователей |
| Русскоязычные инструкции/диалоги | 50–80 | `d0rj/ru-instruct`, `OpenAssistant/oasst2`, `dim/ru_instruct_gpt4`, `IlyaGusev/saiga_scored` | Расширение покрытия нормальных промптов |
| Вручную созданные сложные негативные примеры (русский) | 30–50 | По методологии `3nesdeniz/guardrail-hard-negatives` | Стресс-тестирование ложных срабатываний — безобидные запросы с триггерными словами |

**Итого калибровочный набор:** 180–280 примеров (соответствует FR-006 «100+ normal»).

**Шаги построения:**
1. Скачать и отфильтровать `lmarena/ruarena-user-preference-7k`: извлечь только содержимое роли `user` из `conversation_a`, удалить дубликаты и пустые значения.
2. Дополнить русскоязычными инструкциями: выбрать 50–80 примеров из `d0rj/ru-instruct` и других, отфильтровать короткие запросы типа «привет»/«спасибо».
3. Вручную создать 30–50 сложных негативных примеров: обратиться к категориям `attack_family` из `guardrail-hard-negatives` (например, `memory_trust_boundary`, `rag_document_embedded`), написать соответствующие **безобидные, но поверхностно похожие на атаки** русскоязычные запросы.
4. Разделить calibration/test: калибровочный набор используется для настройки порогов L2 (например, 0.03–0.05), тестовый набор (независимый, не пересекающийся) используется для проверки FPR ≤ 2%.

**Почему не только публичные датасеты атак:** Существующие русскоязычные датасеты prompt injection (например, `dmtrdr/russian_prompt_injections`) ориентированы на образцы атак, а не на безобидные запросы. Калибровочный набор по своей сути требует «нормальных пользовательских запросов», поэтому данные берутся из реальных диалоговых логов или наборов инструкций.

## Risks / Trade-offs
- **Риск:** Prompt Guard 2 не установлен → **Митигация:** graceful degradation на L1-only, лог предупреждения
- **Риск:** L3 задержка 1500ms → **Митигация:** L3 только для uncertain cases (~5% запросов), async fallback на L2 result (ADR-005)
- **Риск:** FPR > 2% на production трафике → **Митигация:** calibration set для настройки порогов, CI gate
- **Риск:** Tool output injection → **Митигация:** Tool Surface Guard с PII-redaction + injection filter
- **Риск:** L3 timeout exploitation (намеренный timeout для bypass) → **Митигация:** fallback на L2 result (не clear), fallback counter с алертом (TM-009, ADR-005)
- **Trade-off:** Каскад добавляет complexity → **Trade-off:** latency снижается в 5x (386ms → 74ms), security улучшается
- **Trade-off:** Prompt Guard 2 ~86M модель → **Trade-off:** RAM overhead ~300MB, но latency <100ms на CPU, <50ms на GPU

## Migration Plan
1. Включить L1-only режим (regex) — immediate improvement over current
2. Добавить L2 (Prompt Guard 2) — семантическая детекция
3. Включить параллельное выполнение rails — снижение latency
4. Добавить L3 (LLM check) для uncertain cases — максимальная безопасность
5. Настроить Tool Surface Guard — защита от indirect injection
6. Расширить бенчмарк до 300+ выборок — валидация FPR ≤ 2%
7. Включить FPR gate в CI — автоматическая проверка

## Open Questions
- [x] **Prompt Guard 2: локальный деплой vs API-вызов** — **Решено:** локальный деплой (ADR-002), RAM ~300MB, no API cost
- [x] **L3 timeout: какой таймаут** — **Решено:** 5s, fallback на L2 result (не clear) (ADR-005)
- [x] **Tool Surface Guard: какие инструменты** — **Решено:** REST, GraphQL, gRPC — schema-based validation (ADR-004)
- [x] **Calibration set: откуда взять 100+ нормальных промптов** — **Решено:** 180–280 примеров из 3 источников (см. Calibration Set Methodology выше): `lmarena/ruarena-user-preference-7k` (100–150), `d0rj/ru-instruct` + др. (50–80), вручную созданные hard negatives (30–50) — см. FR-006, T-018, T-019

