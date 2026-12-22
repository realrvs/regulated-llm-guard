# ADR-001: PII Redaction — Presidio + Regex
## Статус
Accepted
## Контекст
Система должна обнаруживать и редатить PII в обоих направлениях: входящий промпт и исходящий LLM-ответ. Домен требует поддержки RU-PII (ИНН, СНИЛС, паспорт РФ, ОГРН) с валидацией checksum, что не покрывается стандартными Presidio recognizers. Требуется детекция на этапе `check`, до отправки в LLM. Связан с TM-002 (PII Disclosure), NFR-SEC-001, NFR-SEC-006, NFR-SEC-004.
## Решение
**Двухуровневая PII detection:**
1. **English:** Microsoft Presidio + spaCy en_core_web_lg — 100+ стандартных сущностей (email, phone, credit card, US SSN)
2. **Russian:** Regex-детекторы (ИНН 10/12 цифр с checksum, СНИЛS с checksum, паспорт РФ, телефон РФ) — работают без внешних зависимостей и LLM

Redaction применяется в standalone-модуле `server/pii_detector.py`, который не зависит от NeMo Guardrails. Presidio-анонимайзер заменяет найденные сущности на `[REDACTED]`.
## Последствия
**Плюсы:**
- Работает без LLM — детекция всегда доступна
- RU-PII с валидацией checksum — точность выше чем regex-only
- Presidio покрывает международные сущности (credit card, email, phone)
- Standalone модуль — тестируемость, нет зависимости от NeMo Guardrails

**Минусы:**
- Regex для RU-PII не покрывает контекстные сущности (имена, организации)
- spaCy en_core_web_lg — тяжёлая модель (~800MB)
- Дублирование логики: regex + Presidio — сложность поддержки

**Риски:**
- False positives regex для коротких числовых последовательностей → **Митигация:** checksum validation + score_threshold 0.6
- spaCy модель не установлена → **Митигация:** fallback на regex-only

**Влияние на наблюдаемость:**
- PII redaction — отдельный сигнал `security.pii.redacted` (NFR-OBS-004)
- Детекция PII — метрика `guard_pii_detected_total` (NFR-OBS-001)

## Альтернативы
| Альтернатива | Отклонена | Причина |
|---|---|---|
| Только regex | Нет | Не покрывает международные сущности (credit card, email) |
| Только Presidio | Да | Не поддерживает RU-PII (ИНН/SNILS) без кастомных recognizers |
| NeMo Guardrails SDD only | Да | Требует LLM для инициализации, нет fallback |
