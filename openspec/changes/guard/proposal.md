## Why
`guard` — runtime-слой AI-governance для regulated-доменов. Проблема: статическая оценка LLM при деплое (regulated-eval) не выявляет деградацию соответствия в продакшене — модель дрейфует, промпты меняются, PII утекает в исходящих запросах. Нужен непрерывный контроль каждого ответа.

Бизнес-контекст: фича «guard» в домене `guard`, продолжение `regulated-eval`.
Метрики: latency p95 ≤ 150 мс, error rate ≤ 1%, доля заблокированных injection ≥ 95%, PII-leak rate = 0.

## What Changes
- PII-redaction входа и выхода (ИНН, СНИЛС, паспорт РФ, email, телефон)
- Prompt-injection фильтр с порогом блокировки 0.7
- Панель LLM-судей (GigaChat как основной провайдер, stub для тестов): hallucination_rate, citation_accuracy, refusal_correctness
- Аудит с ротацией 90 дней (NDJSON)
- HTTP-сервис с эндпоинтами `POST /check`, `GET /policy`, `GET /report`
- CLI-обёртка `guard.ps1` для локального использования (вызов сервисных эндпоинтов + локальный режим)

## Impact
- Затронутые capabilities: guard, regulated-eval (интеграция метрик)
- Затронутые команды: AI-platform, compliance, security
- Целевые метрики: p95 ≤ 150 мс, error rate ≤ 1%, PII-leak = 0
- Security-профиль: `{"regulatory":["152-ФЗ"],"ai":["RAG","agent"],"assets":["PII","secrets"]}`
- Constraints: PowerShell 7, Pester, 152-ФЗ, OpenTelemetry
