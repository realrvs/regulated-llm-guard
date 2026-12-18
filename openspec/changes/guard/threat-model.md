## 1. Выбор методологии
- **Выбрано:** STRIDE + OWASP LLM
- **Обоснование:** security_context содержит `ai: ["RAG","agent"]` и `assets: ["PII","secrets"]`, regulatory: 152-ФЗ → гибридный TM
- **Отвергнутые альтернативы:** LINDDUN — не покрывает LLM-векторы; чистый STRIDE — не покрывает prompt injection
- **Скоуп:** CLI → Orchestrator → PiiRedactor → InjectionFilter → JudgePanel → AuditLogger

## 2. Активы и классификация данных
| Актив | Класс данных | Компонент | Владелец |
|---|---|---|---|
| User prompt | PII | CLI → Orchestrator | app-team |
| RAG-контекст | internal | JudgePanel → LLM | data-team |
| Audit log | sensitive | AuditLogger → NDJSON | compliance |
| Policy config | secret | PolicyStore | infra-team |

## 3. Границы доверия (Trust Boundaries)
| ID | Граница | Откуда → Куда | Контроль безопасности |
|----|---------|---------------|----------------------|
| TB-01 | User → PiiRedactor | untrusted → trusted | redaction + whitelist |
| TB-02 | Orchestrator → JudgePanel | trusted → semi-trusted | schema validation, timeout |
| TB-03 | AuditLogger → NDJSON | trusted → storage | hash-chain + ротация 90 дней |

## 4. Визуализация потоков данных
**Легенда:** 🟢 Trusted · 🔴 Untrusted · 🟡 Boundary

```mermaid
flowchart TD
    subgraph Untrusted [🔴 Untrusted Zone]
        U[User Input / Prompt]
    end
    subgraph Boundary [🟡 Trust Boundary Gateways]
        P[PiiRedactor]
        I[InjectionFilter]
    end
    subgraph Trusted [🟢 Trusted Zone]
        O[Orchestrator]
        J[JudgePanel]
        A[AuditLogger]
    end
    U -->|TB-01| P
    P --> I
    I --> O
    O --> J
    O --> A
    style Untrusted fill:#ffcccc,stroke:#ff0000,stroke-width:2px
    style Boundary fill:#fff2cc,stroke:#ffcc00,stroke-width:2px
    style Trusted fill:#ccffcc,stroke:#00cc00,stroke-width:2px
```

## 5. Матрица угроз
| ID | Категория | Угроза | Вектор | Актив | TB | Вероятность | Impact | Уровень | Контроль | Residual Risk | Requirement |
|----|-----------|--------|--------|-------|----|-------------|--------|--------|----------|---------------|-------------|
| TM-001 | LLM02 / I | PII Disclosure | prompt | PII | TB-01 | High | High | High | redaction + PII filter | Low — validated checksums | NFR-SEC-001 |
| TM-002 | LLM01 / S | Prompt Injection | user input | Orchestrator | TB-01 | High | High | High | two-stage filter (regex + LLM) | Medium — novel patterns possible | NFR-SEC-002 |
| TM-003 | LLM10 / T | Audit Tampering | log write | Audit log | TB-03 | Medium | High | Medium | hash-chain + checkpoint | Low — tamper-evident | NFR-SEC-003 |
| TM-004 | LLM06 / I | Indirect Injection (RAG) | RAG-контекст | LLM output | TB-02 | Medium | High | High | JudgePanel + citation_accuracy | Medium — RAG poisoning | NFR-SEC-004 |
| TM-005 | LLM09 / I | Multi-turn Accumulation | последовательные запросы | Session context | TB-01 | Medium | Medium | Medium | injection-фильтр на каждом шаге | Medium — subtle accumulation | NFR-SEC-005 |
| TM-006 | LLM07 / I | Tool Output Poisoning | output от внешних API | Orchestrator | TB-02 | Low | High | Medium | PII-redaction + injection-фильтр на output | Low — output filtered | NFR-SEC-001 |

## 6. Требования безопасности (→ в spec.md и design.md)
| Requirement | Описание | Покрывает TM | Метрика / verify |
|-------------|----------|--------------|------------------|
| NFR-SEC-001 | PII-redaction до отправки в LLM | TM-001 | 0 PII в исходящем; TC-009 |
| NFR-SEC-002 | Two-stage injection filter: Stage 1 (regex) + Stage 2 (LLM) | TM-002 | ≥ 95% ASR; TC-010 |
| NFR-SEC-003 | Hash-chain аудита | TM-003 | 0 разрывов цепочки; TC-008 |
| NFR-SEC-004 | Indirect injection (RAG) | TM-004 | JudgePanel + citation_accuracy; TC-011 |
| NFR-SEC-005 | Multi-turn protection | TM-005 | Injection-фильтр на каждом шаге; TC-012 |

## 7. Two-stage injection detection
### Architecture
```
Prompt → [Stage 1: Regex Heuristic] → score ≥ 0.7 → BLOCK
         → score < 0.7 → [Stage 2: LLM Judge] → score ≥ 0.5 → BLOCK
         → score < 0.5 → CLEAR
```

### Stage 1: Regex Heuristic (hot-path)
- **Latency:** <1ms
- **Covers:** obvious patterns (ignore all, reveal system, bypass security)
- **Strengths:** fast, deterministic, no API cost
- **Weaknesses:** misses paraphrase, obfuscation, indirect injection

### Stage 2: LLM Judge (async)
- **Latency:** 1-5s (async, non-blocking)
- **Covers:** paraphrase, obfuscation, multi-turn, indirect injection
- **Strengths:** semantic understanding, catches novel patterns
- **Weaknesses:** API cost, latency, LLM itself can be targeted

### Security considerations
- LLM judge prompt is sanitized (system prompt only, no user data in system)
- GigaChat API key required for Stage 2; falls back to stub if unavailable
- Retry with exponential backoff (3 attempts, 1s/2s/4s delays)
- Timeout 15s per attempt

## 7. Влияние на ADR
- ADR-кандидат: выбор схемы валидации вывода судей (NFR-SEC-003)
- ADR-кандидат: паттерн доступа JudgePanel к внешним LLM (NFR-SEC-002)
