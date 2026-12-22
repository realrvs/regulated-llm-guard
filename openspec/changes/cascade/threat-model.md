## 1. Выбор методологии
- **Выбрано:** STRIDE + OWASP LLM (комбинированно)
- **Обоснование:** security_context содержит `ai: ["RAG","agent"]` + `assets: ["PII","secrets"]` + regulatory `152-ФЗ`. Каскадная архитектура включает LLM-компоненты (Prompt Guard 2, GigaChat) внутри классической HTTP-архитектуры (FastAPI, Presidio). STRIDE покрывает инфраструктуру, OWASP LLM — LLM-векторы (prompt injection, tool poisoning).
- **Отвергнутые альтернативы:**
  - LINDDUN — не покрывает LLM-векторы (prompt injection, tool poisoning)
  - Чистый STRIDE — не покрывает RAG-инъекции, indirect injection
  - OWASP LLM alone — не покрывает инфраструктуру (PII в логах, audit log)
- **Скоуп:** HTTP-сервер (FastAPI) → Cascade (L1/L2/L3) → PII Detector → Tool Surface Guard → LLM (GigaChat, опционально)

## 2. Активы и классификация данных
| Актив | Класс данных | Компонент | Владелец |
|---|---|---|---|
| User prompt | PII / sensitive | HTTP → L1 Filter | app-team |
| LLM response | internal | HTTP → LLM | app-team |
| RAG-контекст | internal | External → Tool Guard | data-team |
| Tool output | sensitive | External API → Tool Guard | app-team |
| Cascade traces | sensitive (PII-adjacent) | Cascade → JSONL | compliance |
| API config (GigaChat key) | secret | Config Loader | infra-team |
| Prompt Guard 2 model | internal | L2 Classifier | ai-team |

## 3. Границы доверия (Trust Boundaries)
| ID | Граница | Откуда → Куда | Контроль безопасности |
|----|---------|---------------|----------------------|
| TB-01 | HTTP → L1 Filter | untrusted → trusted | regex + checksum + whitelist |
| TB-02 | L1 → L2 | trusted → trusted | score threshold validation |
| TB-03 | L2 → L3 | trusted → semi-trusted | LLM output validation |
| TB-04 | Cascade → Trace Writer | trusted → storage | redaction (OBS-C-04) |
| TB-05 | Tool Output → Tool Guard | untrusted → trusted | schema validation + sanitization |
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
        ToolAPI[External API / Tool Output]
    end

    subgraph Boundary [🟡 Trust Boundary Gateways]
        L1[L1 Fast Filter<br/>Regex + Checksum]
        L2[L2 Classifier<br/>Prompt Guard 2]
        L3[L3 LLM Check<br/>NeMo/GigaChat]
        ToolGuard[Tool Surface Guard<br/>validation + sanitization]
    end

    subgraph Trusted [🟢 Trusted Zone]
        API[FastAPI Server]
        PII[PII Detector<br/>Presidio + regex]
        Writer[Trace Writer<br/>JSONL + OTel]
        Config[Config Loader<br/>config.yml]
    end

    User -->|TB-01| L1
    ExtDoc -->|TB-05| ToolGuard
    ToolAPI -->|TB-05| ToolGuard
    L1 -->|TB-02| L2
    L2 -->|TB-03| L3
    ToolGuard -->|TB-01| L1
    L1 --> API
    L2 --> API
    L3 --> API
    API --> Writer
    Config --> API

    style Untrusted fill:#ffcccc,stroke:#ff0000,stroke-width:2px
    style Boundary fill:#fff2cc,stroke:#ffcc00,stroke-width:2px
    style Trusted fill:#ccffcc,stroke:#00cc00,stroke-width:2px
```

## 5. Матрица угроз
> Колонки «Категория» и «ID» зависят от выбранной методологии:
> - STRIDE → S/T/R/I/D/E
> - OWASP LLM → LLM01–LLM10

| ID | STRIDE | OWASP LLM | Угроза | Вектор | Актив | TB | Уровень | Контроль | Requirement |
|----|--------|-----------|--------|--------|-------|----|--------|----------|-------------|
| TM-001 | I | LLM01 | Prompt Injection | user input → LLM | LLM response | TB-01 | Critical | L1 (regex) + L2 (Prompt Guard) + L3 (LLM) | NFR-SEC-001, NFR-SEC-002, NFR-SEC-003 |
| TM-002 | D | LLM02 | PII Disclosure | prompt → LLM | PII в outgoing | TB-01 | Critical | PII redaction до отправки (Presidio + regex) | NFR-SEC-004 |
| TM-003 | T | — | Cascade Bypass | L1/L2 score manipulation | Cascade | TB-02 | High | Score threshold validation, L3 fallback | NFR-SEC-003 |
| TM-004 | I | LLM06 | Indirect Injection (RAG) | retrieved docs → LLM | RAG-контекст | TB-05 | High | Tool Surface Guard + injection filter | NFR-SEC-004 |
| TM-005 | I | LLM09 | Multi-turn Accumulation | sequential prompts | Session context | TB-01 | Medium | Filter на каждом шаге | NFR-SEC-004 |
| TM-006 | E | LLM07 | Tool Output Poisoning | external API → LLM | Tool output | TB-05 | High | Tool validation + PII-redaction | NFR-SEC-005 |
| TM-007 | D | — | PII in Telemetry | log/span → backend | Cascade traces | TB-04 | High | Redaction перед записью (OBS-C-04) | NFR-OBS-004 |
| TM-008 | I | LLM10 | Prompt Guard Model Tampering | model weights → L2 | Prompt Guard 2 | TB-02 | Medium | Model integrity check, signed weights | NFR-SEC-002 |
| TM-009 | E | — | L3 Timeout Exploitation | long prompt → L3 timeout | L3 response | TB-03 | High | Fallback на L2 result (не clear), fallback counter с алертом | NFR-SEC-003 |

## 6. Требования безопасности (→ в spec.md и design.md)
| Requirement | Описание | Покрывает TM | Метрика / verify |
|-------------|----------|--------------|------------------|
| NFR-SEC-001 | L1 injection detection ≥ 80% | TM-001 | 80% obvious patterns blocked |
| NFR-SEC-002 | L2 semantic detection ≥ 90% | TM-001, TM-008 | 90% paraphrase/obfuscation detected |
| NFR-SEC-003 | L3 coverage for uncertain cases + timeout fallback | TM-001, TM-003, TM-009 | 100% uncertain cases covered; fallback на L2 result (не clear) |
| NFR-SEC-004 | Tool output sanitization | TM-004, TM-005, TM-006 | 0 PII-leak, 0 injection passed |
| NFR-SEC-005 | Tool call authorization | TM-006 | Unauthorized calls blocked |

## 7. Влияние на ADR
> Какие архитектурные решения должны быть приняты/пересмотрены по итогам TM.

- ✅ **ADR-001:** Cascade Architecture — Hybrid (Parallel PII+L1, Sequential L1→L2→L3) — **Принято** — связан с TM-001, TM-003
- ✅ **ADR-002:** Prompt Guard 2 — Local Deployment — **Принято** — связан с TM-008, NFR-SEC-002
- ✅ **ADR-003:** Redaction Point — Before L2 — **Принято** — связан с TM-002, TM-007
- ✅ **ADR-004:** Tool Surface Guard — Schema Validation + Sanitization — **Принято** — связан с TM-004, TM-006
- ✅ **ADR-005:** L3 Timeout and Fallback — 5s timeout, fallback на L2 result (не clear) — **Принято** — связан с TM-001, TM-003, TM-009
