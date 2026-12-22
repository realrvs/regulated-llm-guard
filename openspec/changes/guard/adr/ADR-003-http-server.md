# ADR-003: HTTP Server — FastAPI Python вместо PowerShell
## Статус
Accepted
## Контекст
Первоначальная архитектура использовала PowerShell 7 для HTTP-сервиса (`Start-NetHttpListener`). При миграции на Python-стек (NeMo Guardrails, Presidio) возник вопрос: оставить PowerShell-обёртку или перейти на нативный Python-сервер. Требуется production-ready HTTP-сервер с REST API, observability и контейнеризацией. Связан с NFR-001 (latency), NFR-002 (error rate), NFR-003 (availability).
## Решение
**FastAPI (Python) как primary artifact HTTP-сервиса.**

FastAPI предоставляет:
- Auto-generated OpenAPI/Swagger UI (`/docs`)
- Async/await поддержка
- Pydantic validation для request/response
- Встроенный uvicorn сервер
- Простая контейнеризация (Docker)

CLI-обёртка PowerShell удалена — FastAPI — primary artifact.

## Последствия
**Плюсы:**
- Нативная интеграция с Python-стек (NeMo Guardrails, Presidio)
- Auto-generated API docs (`/docs`, `/redoc`)
- Простая контейнеризация (Dockerfile + docker-compose)
- Async поддержка — лучшая throughput при concurrency
- Pydantic validation — типизированные request/response

**Минусы:**
- Требует Python runtime (дополнительная зависимость)
- PowerShell-скрипты не могут вызывать напрямую (только HTTP)
- Нет PowerShell-CLI для локального тестирования

**Риски:**
- Зависимость от Python версии → **Митигация:** Docker-контейнер с pinned version
- PowerShell-интеграция → **Митигация:** HTTP API универсален, любой клиент может вызывать

**Влияние на наблюдаемость:**
- FastAPI middleware — auto-instrumentation для RED-метрики (NFR-OBS-001)
- Uvicorn — встроенные HTTP-метрики

## Альтернативы
| Альтернатива | Отклонена | Причина |
|---|---|---|
| PowerShell + Start-NetHttpListener | Да | Нет native интеграции с Python-стек, нет auto docs |
| PowerShell + python -c wrapper | Да | Лишний процесс, точка отказа, latency overhead |
| Flask | Да | Нет auto OpenAPI, нет async по умолчанию |
