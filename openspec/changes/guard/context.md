# Context
## Feature
- **feature:** guard
- **domain:** guard
- **description:** Runtime AI-governance guard: PII-redaction, prompt-injection filter, judge panel, audit under 152-ФЗ.

## Threat Model
- **Методология:** STRIDE + OWASP LLM
- **Обоснование:** ai непусто и есть PII/регуляторика
- **Ключевые угрозы:** TM-001 (High), TM-002 (High), TM-003 (Medium), TM-004 (High, indirect injection), TM-005 (Medium, multi-turn), TM-006 (High, tool output poisoning)

## Принятые ADR
- ADR-001: Hash-chain аудит (Proposed) — связан с TM-003
- ADR-002: JudgePanel — GigaChat как основной провайдер (Proposed) — связан с TM-002
- ADR-003: HTTP-сервис как primary artifact, CLI как обёртка (Proposed)

## Согласованные endpoints
- `POST /check` — проверка пары prompt/response
- `GET /policy` — текущая политика
- `GET /report` — экспорт отчёта

## Решённые вопросы
- **LLM-судья:** GigaChat API как основной провайдер (корпоративный стандарт, 152-ФЗ). Для тестов — `StubJudgePanel` с детерминированными значениями.
- **Human-in-the-loop:** не требуется на MVP. Переводится в backlog для фазы production-hardening.

## Пропущенные артефакты
(пока нет)
