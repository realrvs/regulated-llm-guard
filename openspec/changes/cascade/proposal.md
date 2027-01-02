## Why
Текущая архитектура guard (Prompt → PII → Injection → LLM) имеет явные недостатки: обнаружение инъекций зависит от LLM (GigaChat), задержка высока (386ms avg, 1470ms в строгом режиме NeMo), а при отказе от LLM частота пропусков достигает 33%. В интерактивных сценариях задержка >1.4s неприемлема.

Бизнес-контекст: фича «cascade» в домене `guard`, эволюция существующего guard-сервиса. Текущий бенчмарк (40 промптов) недостаточен для оценки реального FPR. Требуется замена последовательного конвейера на каскадную многоуровневую архитектуру с параллельным выполнением.

Метрики: latency p95 ≤ 100ms (без LLM), FPR ≤ 2%, PII-leak rate = 0, injection detection recall ≥ 90% (с L3).

## What Changes
- Каскадная архитектура: L1 (regex <5ms) → L2 (Prompt Guard 2 ~74ms) → L3 (LLM 300-1500ms, только для неопределённых)
- Параллельное выполнение input rails (PII + injection одновременно)
- Защита tool surface (tool outputs, tool calls, range validation)
- Расширенный бенчмарк: 300+ выборок (200+ normal, 100+ injection), разделение на calibration/test sets
- FPR ≤ 2% как gate в CI

## Impact
- Затронутые capabilities: guard (injection detection, PII redaction, benchmark)
- Затронутые команды: AI-platform, security, compliance
- Целевые метрики: p95 ≤ 100ms (без LLM), FPR ≤ 2%, PII-leak = 0, injection recall ≥ 90%
- Security-профиль: `{"regulatory":["152-ФЗ"],"ai":["RAG","agent"],"assets":["PII","secrets"]}`
