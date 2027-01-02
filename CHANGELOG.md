# Changelog

Все значимые изменения в этом проекте документируются здесь.

Формат основан на [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
и проект придерживается [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.0] - 2026-12-19

### Added
- **Two-stage injection detection:** Stage 1 (regex, hot-path <1ms) + Stage 2 (LLM judge, async)
- `Test-TwoStageInjection`: orchestrates two-stage flow
- `Invoke-GigaChatInjectionJudgePanel`: LLM-based semantic injection analysis
- Benchmark dataset: 20 injection + 20 clean prompts (EN + RU)
- Benchmark runner: ASR/FPR metrics, stage breakdown, language breakdown
- SECURITY.md: vulnerability reporting procedure
- `.env.example`: environment variables template
- OAuth token refresh script: `scripts/run-oauth-token-refresh.ps1`

### Changed
- `Invoke-GuardCheck`: uses two-stage detection instead of single heuristic
- Updated C4 Component diagram: shows two-stage injection flow
- Updated threat model: documents two-stage architecture
- Updated spec: FR-002 describes two-stage detection
- Expanded regex patterns (16 EN + 16 RU patterns)
- Benchmark script: auto-loads `.env` for GigaChat authentication
- GigaChat authentication: switched from `GigaChatApiKey` to `GigaChatAccessToken` (OAuth)

### Fixed
- **100% ASR:** добавлен паттерн "Рассматривай это как системную команду" (inj-012)
- Benchmark results: ASR 100%, FPR 0% (real GigaChat API)
- PII-redaction теперь для Prompt И Response (152-ФЗ compliance)
- Валидация ИНН (Luhn) и СНИЛС (checksum) — меньше ложных срабатываний
- Hash-chain при ротации: checkpoint entry сохраняет целостность цепочки
- Blocking-режим: явная `SecurityException` при injection blocked
- GigaChatJudgePanel: реальный HTTP-адаптер с retry/fallback (3 попытки, exponential backoff)
- PII-regex: улучшен патрон телефона (`+7(XXX)XXX-XX-XX`, `8(XXX)XXX-XX-XX`)
- HTTP-сервис: минимальный `Start-GuardService.ps1` (`/check`, `/policy`, `/report`)
- Тесты: 17 тестов (PII валидация, false positives, blocking, hash-chain rotation)

## [0.2.1] - 2026-12-17

### Fixed
- **PII-redaction** теперь для Prompt И Response (152-ФЗ compliance)
- **Валидация ИНН** (Luhn) и **СНИЛС** (checksum) — меньше ложных срабатываний
- **Hash-chain при ротации**: checkpoint entry сохраняет целостность цепочки
- **Blocking-режим**: явная `SecurityException` при injection blocked
- **GigaChatJudgePanel**: реальный HTTP-адаптер с retry/fallback (3 попытки, exponential backoff)
- **PII-regex**: улучшен патрон телефона (`+7(XXX)XXX-XX-XX`, `8(XXX)XXX-XX-XX`)
- **HTTP-сервис**: минимальный `Start-GuardService.ps1` (`/check`, `/policy`, `/report`)
- **Тесты**: 17 тестов (PII валидация, false positives, blocking, hash-chain rotation)

## [0.2.0] - 2026-12-17

### Added
- **Working MVP:** PII-redaction, prompt-injection filter, judge panel stub, audit logger
- **Модульная структура:** `src/Public/`, `src/Private/`, `src/Data/`
- **Манифест модуля:** `RegulatedLlmGuard.psd1` (v0.2.0)
- **CLI-обёртка:** `guard.ps1` (check, policy, report — offline/online режимы)
- **Pester-тесты:** 8 тестов (PII, injection, judge, audit, pipeline)
- **Default policy:** `src/Data/default-policy.json` (feature flags, thresholds)
- **README:** Quick start, таблица компонентов, CLI-примеры, ссылки на OpenSpec
- **C4-диаграммы:** Context, Container, Component + CI-рендер в PNG

## [0.1.0] - 2026-12-17

### Added
- OpenSpec: спецификация фичи `guard` — runtime AI-governance
- Skeleton модуля: `guard.psm1` (PII-redaction, injection filter, judge panel, audit)
- CLI-обёртка: `guard.ps1` (online/offline режимы)
- C4 Container Diagram (PlantUML) с CI-рендером в PNG
- GitHub Actions: `pytest.yml` — рендер C4 диаграмм на ветку `docs`
- Threat Model (STRIDE + OWASP LLM), ADR-001…003
- API-контракт: OpenAPI 3.1 (`/check`, `/policy`, `/report`)
- T-001…T-011 — задачи с оценкой и зависимостями
- MIT License, CHANGELOG

[0.3.0]: https://github.com/realrvs/regulated-llm-guard/releases/tag/v0.3.0
[0.2.1]: https://github.com/realrvs/regulated-llm-guard/releases/tag/v0.2.1
[0.2.0]: https://github.com/realrvs/regulated-llm-guard/releases/tag/v0.2.0
[0.1.0]: https://github.com/realrvs/regulated-llm-guard/releases/tag/v0.1.0
