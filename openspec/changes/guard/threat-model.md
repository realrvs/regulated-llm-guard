## 1. Выбор методологии
- **Выбрано:** STRIDE + OWASP LLM (комбинированно)
- **Обоснование:** security_context содержит `ai: ["RAG","agent"]` + `assets: ["PII","secrets"]` + regulatory `152-ФЗ`. Гибридная система: LLM-компоненты (NeMo Guardrails, GigaChat) внутри классической HTTP-архитектуры (FastAPI, Presidio). STRIDE покрывает инфраструктуру, OWASP LLM — LLM-векторы.
- **Отвергнутые альтернативы:**
  - LINDDUN — не покрывает LLM-векторы (prompt injection, tool poisoning)
  - Чистый STRIDE — не покрывает RAG-инъекции, indirect injection
  - OWASP LLM alone — не покрывает инфраструктуру (PII в логах, audit log)
- **Скоуп:** HTTP-сервер (FastAPI) → PII Detector → Injection Filter → Trace Writer → LLM (GigaChat, опционально)

## 2. Активы и классификация данных
| Актив | Класс данных | Компонент | Владелец |
|---|---|---|---|
| User prompt | PII / sensitive | HTTP → PII Detector | app-team |
| LLM response | internal | HTTP → LLM | app-team |
| RAG-контекст | internal | External → Injection Filter | data-team |
| Audit traces | sensitive (PII-adjacent) | Trace Writer → JSONL | compliance |
| API config (GigaChat key) | secret | Config Loader | infra-team |
| Policy config | internal | Config Loader → Server | infra-team |

## 3. Границы доверия (Trust Boundaries)
| ID | Граница | Откуда → Куда | Контроль безопасности |
|----|---------|---------------|----------------------|
| TB-01 | HTTP → PII Detector | untrusted → trusted | redaction + rate-limit |
| TB-02 | PII Detector → Injection Filter | trusted → trusted | clean data invariant |
| TB-03 | Injection Filter → LLM | trusted → semi-trusted | redaction + injection check |
| TB-04 | Server → Trace Writer | trusted → storage | redaction (OBS-C-04) |
| TB-05 | Trace Writer → OTLP | trusted → untrusted (network) | TLS + auth |
| TB-06 | Config Loader → Server | trusted → trusted | file permissions, no secrets in config |

## 4. Визуализация потоков данных (цветовая кодировка)
**Легенда:**
- 🟢 **Trusted** — компоненты под нашим контролем
- 🔴 **Untrusted** — внешние источники ввода
- 🟡 **Boundary / Gateway** — точки пересечения границ доверия

```mermaid
flowchart TD
    subgraph Untrusted [🔴 Untrusted Zone]
        User[User Input / Prompt]
        ExtDoc[External Documents / RAG Context]
        OTEL[OTLP Backend / Tempo / Loki]
    end

    subgraph Boundary [🟡 Trust Boundary Gateways]
        Redactor[PII Detector<br/>Presidio + regex]
        Filter[Injection Filter<br/>NeMo Guardrails + pattern]
    end

    subgraph Trusted [🟢 Trusted Zone]
        API[FastAPI Server]
        Writer[Trace Writer<br/>JSONL + OTel]
        Config[Config Loader<br/>config.yml]
    end

    User -->|TB-01| Redactor
    ExtDoc -->|TB-03| Filter
    Redactor -->|TB-02| Filter
    Filter -->|TB-03| API
    API --> Writer
    Writer -->|TB-05| OTEL
    Config -->|TB-06| API

    style Untrusted fill:#ffcccc,stroke:#ff0000,stroke-width:2px
    style Boundary fill:#fff2cc,stroke:#ffcc00,stroke-width:2px
    style Trusted fill:#ccffcc,stroke:#00cc00,stroke-width:2px
```

## 5. Матрица угроз
> Risk = Likelihood (1–5) × Impact (1–5). Max = 25.

| ID | STRIDE | OWASP LLM | Угроза | Вектор | Актив | TB | L | I | Risk | Контроль | Requirement |
|----|--------|-----------|--------|--------|-------|----|---|---|------|----------|-------------|
| TM-001 | I | LLM01 | Prompt Injection | user input → LLM | LLM response | TB-03 | 5 | 4 | **20** | NeMo Guardrails rails + pattern matching | NFR-SEC-002 |
| TM-002 | D | LLM02 | PII Disclosure | prompt → LLM | PII в outgoing | TB-01 | 4 | 5 | **20** | PII redaction до отправки (Presidio + regex) | NFR-SEC-001, NFR-SEC-006 |
| TM-003 | T | — | Audit Log Tampering | trace writer → JSONL | Audit traces | TB-04 | 3 | 4 | **12** | Structured logging, rotation policy | NFR-SEC-003 |
| TM-004 | I | LLM06 | Indirect Injection (RAG) | retrieved docs → LLM | RAG-контекст | TB-03 | 4 | 4 | **16** | Injection filter на RAG-контексте | NFR-SEC-004 |
| TM-005 | I | LLM09 | Multi-turn Accumulation | sequential prompts | Session context | TB-01 | 3 | 3 | **9** | Фильтр на каждом шаге | NFR-SEC-005 |
| TM-006 | E | LLM07 | Tool Output Poisoning | external API → LLM | Tool output | TB-03 | 3 | 3 | **9** | PII-redaction + injection filter на output | NFR-SEC-001 |
| TM-007 | D | — | PII in Telemetry | log/span → backend | Audit traces | TB-04 | 4 | 4 | **16** | Redaction перед записью (OBS-C-04) | NFR-OBS-004 |
| TM-008 | E | LLM10 | Excessive Agency | tool-calling → external API | API keys | TB-03 | 2 | 3 | **6** | Least-privilege access | NFR-SEC-006 |

### Top-3 для immediate mitigation
1. **TM-001 (Risk 20)** — Prompt Injection → LLM. Контроль: NeMo Guardrails rails + pattern matching fallback. NFR-SEC-002, P0
2. **TM-002 (Risk 20)** — PII Disclosure → LLM. Контроль: PII redaction до отправки (Presidio + regex checksum validation). NFR-SEC-001, NFR-SEC-006, P0
3. **TM-007 (Risk 16)** — PII в телеметрии. Контроль: redaction перед записью в JSONL/OTLP. NFR-OBS-004, OBS-C-04, P0

## 6. Требования безопасности (→ в spec.md и design.md)
| Requirement | Описание | Покрывает TM | Метрика / verify |
|-------------|----------|--------------|------------------|
| NFR-SEC-001 | PII-leak rate = 0 | TM-002, TM-006 | 0 PII в outgoing; benchmark: 1000 промптов |
| NFR-SEC-002 | Injection block rate ≥ 90% (с LLM) | TM-001, TM-004, TM-005 | ≥ 90% recall на 40-промпт датасете |
| NFR-SEC-003 | Structured audit с retention | TM-003 | 0 разрывов, ротация > 90 дней |
| NFR-SEC-004 | Indirect injection (RAG) | TM-004 | Injection filter на RAG-контексте |
| NFR-SEC-005 | Multi-turn protection | TM-005 | Фильтр на каждом шаге |
| NFR-SEC-006 | PII redaction before LLM | TM-002 | `pii_details.prompt.redacted_text` содержит [REDACTED] |
| NFR-OBS-004 | PII redaction в телеметрии | TM-007 | 0 сырых PII в JSONL/OTLP |

## 7. Влияние на ADR
> Какие архитектурные решения должны быть приняты/пересмотрены по итогам TM.

- **ADR-кандидат:** Выбор схемы PII redaction (Presidio + regex vs только regex) — TM-002, NFR-SEC-001
- **ADR-кандидат:** Injection detection: NeMo Guardrails rails vs standalone pattern matching — TM-001, NFR-SEC-002
- **ADR-кандидат:** Точка redaction в стеке (до vs после NeMo Guardrails) — TM-002, TM-007, NFR-OBS-004
- **ADR-кандидат:** Аутентификация на `/check` — защита от unauthorized access к PII-данным
- **ADR-кандидат:** Rate limiting на `/check` — защита от abuse и DoS
