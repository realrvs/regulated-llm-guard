## Context
Фича «guard» в домене `guard`: runtime-слой AI-governance для regulated-доменов. Продолжение `regulated-eval`: eval — статическая оценка при деплое, guard — непрерывный контроль в продакшене. Ограничения: PowerShell 7, Pester, 152-ФЗ, OpenTelemetry.

## Goals / Non-Goals
**Goals:**
- PII-redaction входа/выхода
- Prompt-injection фильтр с порогом
- Панель LLM-судей с порогами (GigaChat — основной провайдер, stub — для тестов)
- Аудит с ротацией 90 дней
- HTTP-сервис с эндпоинтами check/policy/report
- CLI-обёртка `guard.ps1` для локального использования

**Non-Goals:**
- Обучение моделей
- Замена WAF
- Хранение сырых PII
- CLI как основной интерфейс (CLI — обёртка над HTTP-сервисом)

## Decisions
### Компонентная архитектура
Слои: HTTP-сервис / CLI-wrapper → Orchestrator → {PiiRedactor, InjectionFilter, JudgePanel, AuditLogger} → PolicyStore.
**Primary artifact:** HTTP-сервис (PowerShell Universal / Posh-SSH или самодостаточный `Start-NetHttpListener`).
**Secondary artifact:** CLI-обёртка `guard.ps1` — вызывает HTTP-эндпоинты в онлайн-режиме или напрямую модуль в offline-режиме.
JudgePanel абстрагирован: `StubJudgePanel` (детерминированные значения для тестов) и `GigaChatJudgePanel` (HTTP-адаптер к GigaChat API с retry/fallback).

### Потоки данных
```mermaid
flowchart TD
    A[HTTP-сервис] --> B[Orchestrator]
    A2[CLI-wrapper] --> B2[Orchestrator]
    B --> C[PiiRedactor]
    B --> D[InjectionFilter]
    B --> E[JudgePanel]
    B --> F[AuditLogger]
    C --> G[(PolicyStore)]
    D --> G
    E --> G
    F --> H[(NDJSON log)]
    style A fill:#ccffcc,stroke:#00cc00
    style A2 fill:#fff2cc,stroke:#ffcc00
```

### Технологический стек
| Слой | Технология | Обоснование |
|---|---|---|
| HTTP-сервис | PowerShell 7 + `Start-NetHttpListener` | Нативный для инфраструктуры, кроссплатформенность |
| CLI-обёртка | PowerShell 7 (`guard.ps1`) | Локальное использование, тестирование |
| Тесты | Pester | Стандарт для PowerShell |
| Аудит | NDJSON + hash-chain | Tamper-evident, простота ротации |
| Наблюдаемость | OpenTelemetry | Сквозная корреляция W3C traceparent |
| LLM-судья | GigaChat API | Корпоративный стандарт, 152-ФЗ compliance |
| Регуляторика | 152-ФЗ | PII-redaction, аудит 90 дней |

## Risks / Trade-offs
- **Риск**: ложные срабатывания injection-фильтра → **Митигация**: порог 0.7 + whitelist
- **Риск**: latency панели судей → **Митигация**: stub в hot-path, асинхронная оценка
- **Trade-off**: hash-chain аудита усложняет параллельную запись → **Митигация**: очередь + single-writer

## Migration Plan
1. Включить guard в shadow-mode (только логирование)
2. Включить blocking для injection
3. Включить blocking для PII-leak
4. Перевести JudgePanel на реальные LLM

## Open Questions
- [ ] Какой LLM-судья основной: GigaChat или локальная модель?
- [ ] Нужен ли human-in-the-loop для Critical-угроз?
