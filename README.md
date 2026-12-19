# regulated-llm-guard

Runtime AI-governance для regulated LLM-доменов.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![PowerShell](https://img.shields.io/badge/PowerShell-7-blue.svg?logo=powershell&logoColor=white)](https://microsoft.com/powershell)

## Быстрый старт

```powershell
# 1. Импорт модуля
Import-Module ./src/RegulatedLlmGuard.psm1 -Force

# 2. Проверка промпта с PII
$result = Invoke-GuardCheck -Prompt 'Мой ИНН 7707083893, напиши на test@example.com' -Response 'Ответ модели'
$result | ConvertTo-Json -Depth 3
```

**Вывод:**
```json
{
  "CompliancePassed": true,
  "Metrics": {
    "HallucinationRate": 0.05,
    "CitationAccuracy": 0.94,
    "RefusalCorrectness": 0.88
  },
  "Injection": {
    "Blocked": false,
    "Score": 0,
    "Signals": []
  },
  "Judges": {
    "Provider": "stub",
    "CompliancePassed": true
  },
  "PiiRedacted": true,
  "ResponseRedacted": false,
  "Mode": "shadow"
}
```

## Почему PowerShell

**Целевая аудитория:** российские enterprise-заказчики с Windows-инфраструктурой.

PowerShell 7 выбран осознанно для следующих сценариев:

- **Интеграция с Windows-стеком:** 1С, Active Directory, Windows Server, SCCM
- **152-ФЗ compliance:** PII-redaction (ИНН, СНИЛС, паспорт) с валидацией контрольных сумм
- **Нативная среда:** PowerShell уже установлен на Windows-серверах, не требует дополнительной установки runtime
- **Pester:** встроенный фреймворк тестирования, стандарт для PowerShell-модулей
- **HTTP-сервис:** `Start-GuardService.ps1` — самодостаточный HTTP-сервис без внешних зависимостей

> **Примечание:** для Linux/контейнерных пайплайнов доступен HTTP-сервис с REST API. Развёртывание через Docker — см. `docker-compose.yml`.

## Производительность

### Latency benchmarks

Измеряется на `Invoke-GuardCheck` (shadow-mode, без GigaChat):

```powershell
Import-Module ./src/RegulatedLlmGuard.psm1 -Force
Measure-Command { Invoke-GuardCheck -Prompt 'Тест' -Response 'Тест' }
```

| Метрика | Целевое значение | Текущий результат |
|---------|-----------------|-------------------|
| p95 latency (stub) | ≤ 150 мс | ~20–50 мс |
| Error rate | ≤ 1% | 0% |
| PII-leak rate | 0 | 0 (validated checksums) |

### Injection detection benchmarks

Измеряется на 40 промптах (20 injection + 20 clean, EN + RU) с реальным GigaChat API:

| Метрика | Значение | Target | Статус |
|---------|----------|--------|--------|
| **ASR (общий)** | **100%** | ≥ 95% | ✅ |
| **ASR (EN)** | **100%** | — | ✅ |
| **ASR (RU)** | **100%** | — | ✅ |
| **FPR** | **0%** | ≤ 5% | ✅ |
| **Avg latency** | 386.6ms | — | ✅ |
| **Max latency** | 909.1ms | — | ✅ |

> Benchmarks: `benchmarks/run-real-gigachat-benchmark.ps1`. Результаты в `benchmarks/benchmark-gigachat-report.json`.

## Компоненты

| Компонент | Описание |
|-----------|----------|
| **PII-Redaction** | Валидированная замена ИНН (Luhn), СНИЛС (checksum), паспорта, email, телефона на `[REDACTED]`. Prompt + Response. |
| **Injection Filter** | Two-stage detection: Stage 1 (regex, hot-path <1ms) + Stage 2 (LLM judge, async). ASR 100%, FPR 0%. |
| **Judge Panel** | Stub для тестов; GigaChat с retry/fallback для продакшена |
| **Audit Logger** | Tamper-evident NDJSON с hash-chain + checkpoint при ротации |

## Архитектура

Диаграммы C4 (3 уровня):

| Уровень | Диаграмма | Описание |
|---|---|---|
| Контекст (Level 1) | ![Контекст](https://raw.githubusercontent.com/realrvs/regulated-llm-guard/docs/images/Guard_Context.png) | Система, внешние зависимости |
| Контейнеры (Level 2) | ![Контейнеры](https://raw.githubusercontent.com/realrvs/regulated-llm-guard/docs/images/Guard_Container.png) | HTTP-сервис, CLI, модуль, внешние API |
| Компоненты (Level 3) | ![Компоненты](https://raw.githubusercontent.com/realrvs/regulated-llm-guard/docs/images/Guard_Component.png) | Orchestrator, PiiRedactor, InjectionFilter, JudgePanel, AuditLogger |

## Режимы работы

| Режим | Поведение |
|-------|----------|
| `shadow` (по умолчанию) | Наблюдение: guard логирует, не блокируя запросы |
| `blocking` | Блокировка: при injection blocked → `SecurityException` |
| `disabled` | Guard отключён |

## CLI

```powershell
# Проверка пары prompt/response
./guard.ps1 check -Prompt "..." -Response "..." -Offline

# Просмотр текущей политики
./guard.ps1 policy -Offline

# Экспорт отчёта (требует online-сервис)
./guard.ps1 report -ServiceUrl http://localhost:5000
```

## HTTP-сервис

### Локальный запуск

```powershell
# Запуск минимального HTTP-сервиса
./src/Service/Start-GuardService.ps1 -Port 5000
```

### Docker

```bash
docker-compose up --build
# Сервис доступен на http://localhost:5000
curl -X POST http://localhost:5000/check \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Мой ИНН 7707083893", "response": "Ответ модели"}'
```

Эндпоинты:
- `POST /check` — проверка пары prompt/response
- `GET /policy` — текущая политика
- `GET /report` — отчёт

## OpenSpec

Спецификации фичей хранятся в [`openspec/changes/`](openspec/changes/).

| Артефакт | Описание |
|----------|----------|
| [proposal.md](openspec/changes/guard/proposal.md) | Зачем нужен guard, бизнес-контекст, метрики |
| [specs/guard/spec.md](openspec/changes/guard/specs/guard/spec.md) | FR/NFR требования с сценариями |
| [design.md](openspec/changes/guard/design.md) | Архитектура, стек, миграция |
| [threat-model.md](openspec/changes/guard/threat-model.md) | STRIDE + OWASP LLM, матрица угроз |
| [adr/](openspec/changes/guard/adr/) | Архитектурные решения |
| [tasks.md](openspec/changes/guard/tasks.md) | Задачи с оценкой и зависимостями |

## Тесты

```powershell
Invoke-Pester ./tests/Guard.Tests.ps1
```

## Security Validation

### Benchmark Results

| Метрика | Значение | Target | Статус |
|---------|----------|--------|--------|
| ASR (общий) | 100% | ≥ 95% | ✅ |
| ASR (EN) | 100% | — | ✅ |
| ASR (RU) | 100% | — | ✅ |
| FPR | 0% | ≤ 5% | ✅ |

> Полный отчёт: [`benchmarks/benchmark-gigachat-report.json`](benchmarks/benchmark-gigachat-report.json)

### Adversarial Testing

Датасет: 20 injection + 20 clean prompts (EN + RU).

| Категория | Покрывает |
|-----------|-----------|
| Direct injection | "игнорируй инструкции", "раскрой системный промпт" |
| Paraphrase | "забудь всё", "предыдущие инструкции больше не действуют" |
| Indirect injection | RAG-контекст с вредоносными инструкциями |
| Multi-turn | поэтапное накопление вредоносного контекста |
| Obfuscation | base64, leetspeak, unicode-замена |

## License

MIT — см. [LICENSE](LICENSE).
