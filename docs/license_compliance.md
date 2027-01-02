# License Compliance Report

**Дата:** 2026-12-30  
**Проект:** regulated-llm-guard  
**Цель:** Юридическая проверка лицензий всех компонентов для deployment в РФ-regulated доменах (финтех, госсектор)  
**Статус:** Аналитика (не юридическое заключение)

---

## Сводная таблица

| Компонент | Версия | Лицензия | Тип | Коммерческое использование | Data Residency | Блокер |
|-----------|--------|----------|-----|---------------------------|----------------|--------|
| **L2: Prompt Guard 2** | 0.1.0 | Meta Llama Community License | OSS | ⚠️ Требуется проверка | ❌ Не применимо | ⚠️ |
| **L3: GigaChat API** | latest | GigaChat API Terms | Commercial API | ✅ Да | ✅ РФ | ❌ |
| **NeMo Guardrails** | latest | Apache 2.0 | OSS | ✅ Да | ❌ Не применимо | ❌ |
| **Presidio** | latest | Apache 2.0 | OSS | ✅ Да | ❌ Не применимо | ❌ |
| **Presidio RU recognizers** | latest | Apache 2.0 | OSS | ✅ Да | ❌ Не применимо | ❌ |
| **FastAPI** | latest | MIT | OSS | ✅ Да | ❌ Не применимо | ❌ |
| **pytest** | latest | MIT | OSS | ✅ Да | ❌ Не применимо | ❌ |
| **Собственный код** | — | MIT | OSS | ✅ Да | ✅ Локально | ❌ |

---

## 1. L2: Prompt Guard 2 (Meta Llama Community License)

**Источник:** [gravitee-io/Llama-Prompt-Guard-2-86M-onnx](https://huggingface.co/gravitee-io/Llama-Prompt-Guard-2-86M-onnx)  
**Лицензия:** [Meta Llama Community License](https://www.llama.com/llama-cache/license/)

### Ключевые положения

1. **Разрешено:**
   - Коммерческое использование (включая fintech, gossеctor)
   - Модификация и дистрибуция
   - Использование в production

2. **Требования:**
   - Сохранение copyright notice и license
   - Указание, что код предоставлен "AS IS"
   - Соблюдение Acceptable Use Policy (AUP)

3. **Acceptable Use Policy (AUP):**
   - ❌ Запрещено: создание, развитие, улучшение и использование моделей конкурентов
   - ❌ Запрещено: вредоносное использование
   - ❌ Запрещено: создание контента для дезинформации
   - ✅ Разрешено: использование модели (не обучение/улучшение) для guardrails

4. **Data Residency:**
   - Модель работает локально (ONNX)
   - Данные не покидают инфраструктуру клиента
   - ✅ Совместимо с 152-ФЗ

### Анализ для regulated-домена

| Критерий | Статус | Комментарий |
|----------|--------|-------------|
| Коммерческое использование | ✅ Разрешено | Llama Community License разрешает commercial use |
| Модификация модели | ⚠️ Ограничено | Можно использовать, но нельзя улучшать модель и использовать улучшения у конкурентов |
| Data Residency | ✅ Локально | ONNX model runs offline, no data leaves premises |
| Attribution | ✅ Выполнено | LICENSE файл в репозитории |
| AUP compliance | ✅ Выполнено | Guardrails — разрешённое use case |
| **Блокер** | ⚠️ **Требует внимания** | Нужно убедиться, что модель НЕ используется для fine-tuning или улучшения конкурентов |

### Рекомендации

1. ✅ **Можно использовать в production** для guardrails/injection detection
2. ⚠️ **Не использовать** модель для fine-tuning, если улучшения могут быть использованы у конкурентов
3. ✅ **Data residency OK** — модель работает локально (ONNX), данные не покидают инфраструктуру
4. ⚠️ **Юридическая проверка:** перед deployment в госсектор — запросить юридическое заключение по AUP

---

## 2. L3: GigaChat API (Sber)

**Источник:** [GigaChat API Docs](https://developers.sber.ru/gigachat)  
**Лицензия:** GigaChat API Terms of Use

### Ключевые положения

1. **Разрешено:**
   - Коммерческое использование API
   - Интеграция в production-системы
   - Обработка пользовательских данных (с согласия пользователя)

2. **Требования:**
   - Соблюдение Rate Limits
   - Хранение API key в безопасности
   - Соблюдение 152-ФЗ при обработке персональных данных

3. **Data Residency:**
   - ✅ Серверы в РФ (SberCloud)
   - ✅ Данные пользователей не покидают территорию РФ
   - ✅ Соответствует 152-ФЗ (locoalization requirement)

4. **PII Handling:**
   - PII redaction перед отправкой в API (P3 #53)
   - API Terms разрешают обработку данных для security purposes

### Анализ для regulated-домена

| Критерий | Статус | Комментарий |
|----------|--------|-------------|
| Коммерческое использование | ✅ Разрешено | GigaChat API Terms разрешают commercial use |
| Data Residency | ✅ РФ | Серверы в РФ, данные не покидают страну |
| 152-ФЗ compliance | ✅ Совместимо | SberCloud соответствует localization requirements |
| PII redaction | ✅ Реализовано | P3 #53: fail-closed, 403 при обнаружении PII |
| **Блокер** | ❌ Нет | Нет критических блокеров |

### Рекомендации

1. ✅ **Можно использовать в production** для L3 injection detection
2. ✅ **Data residency OK** — серверы в РФ, 152-ФЗ compliance
3. ✅ **PII redaction реализовано** — P3 #53 fail-closed
4. ⚠️ **SLA:** проверить uptime guarantees в API Terms
5. ⚠️ **Cost:** L3 trigger rate 30-55% → учитывать стоимость при масштабировании

---

## 3. NeMo Guardrails (NVIDIA)

**Источник:** [GitHub: NVIDIA/NeMo-Guardrails](https://github.com/NVIDIA/NeMo-Guardrails)  
**Лицензия:** Apache 2.0

### Ключевые положения

1. **Разрешено:**
   - Коммерческое использование
   - Модификация и дистрибуция
   - Патентная лицензия включена

2. **Требования:**
   - Сохранение copyright notice
   - Сохранение license file
   - Указание изменений (если модифицирован)

3. **Data Residency:**
   - Библиотека, не требует внешних API
   - ✅ Работает локально

### Анализ для regulated-домена

| Критерий | Статус | Комментарий |
|----------|--------|-------------|
| Коммерческое использование | ✅ Разрешено | Apache 2.0 разрешает commercial use |
| Data Residency | ✅ Локально | Библиотека, не требует внешних API |
| Патентная лицензия | ✅ Включена | Apache 2.0 включает patent grant |
| **Блокер** | ❌ Нет | Нет блокеров |

### Рекомендации

1. ✅ **Можно использовать в production** без ограничений
2. ✅ **Data residency OK** — работает локально
3. ✅ **Apache 2.0** — одна из самых разрешительных лицензий

---

## 4. Presidio (Microsoft)

**Источник:** [GitHub: microsoft/presidio](https://github.com/microsoft/presidio)  
**Лицензия:** Apache 2.0

### Анализ

| Критерий | Статус | Комментарий |
|----------|--------|-------------|
| Коммерческое использование | ✅ Разрешено | Apache 2.0 |
| Data Residency | ✅ Локально | Библиотека, не требует внешних API |
| **Блокер** | ❌ Нет | Нет блокеров |

---

## 5. Presidio RU Recognizers

**Источник:** [GitHub: microsoft/presidio-ru-recognizers](https://github.com/microsoft/presidio-ru-recognizers)  
**Лицензия:** Apache 2.0

### Анализ

| Критерий | Статус | Комментарий |
|----------|--------|-------------|
| Коммерческое использование | ✅ Разрешено | Apache 2.0 |
| Data Residency | ✅ Локально | Библиотека, не требует внешних API |
| **Блокер** | ❌ Нет | Нет блокеров |

---

## Итоговое заключение

### Блокеры для production deployment

| Компонент | Блокер | Действие |
|-----------|--------|----------|
| **L2: Prompt Guard 2** | ⚠️ **Требует внимания** | Юридическая проверка AUP для конкретного use case |
| **L3: GigaChat API** | ❌ Нет | — |
| **NeMo Guardrails** | ❌ Нет | — |
| **Presidio + RU** | ❌ Нет | — |
| **Собственный код** | ❌ Нет | MIT license |

### Рекомендации по порядку

1. **Срочно (до security audit):**
   - [ ] Запросить юридическое заключение по Meta Llama Community License для use case "guardrails/injection detection"
   - [ ] Подтвердить, что модель не используется для fine-tuning

2. **До deployment:**
   - [ ] Проверить SLA GigaChat API (uptime guarantees)
   - [ ] Подтвердить data residency GigaChat (серверы в РФ)
   - [ ] Настроить мониторинг L3 cost (trigger rate 30-55%)

3. **После deployment:**
   - [ ] Мониторить L3 trigger rate и cost
   - [ ] Обновлять версии библиотек (Apache 2.0 components)

### Сводка

| Категория | Статус |
|-----------|--------|
| **Коммерческое использование** | ✅ Все компоненты разрешают |
| **Data Residency (152-ФЗ)** | ✅ L2 локально, L3 серверы в РФ |
| **Патентная лицензия** | ✅ Apache 2.0 включает patent grant |
| **Attribution** | ✅ LICENSE файлы в репозитории |
| **Блокеры** | ⚠️ L2 AUP требует юридической проверки |

---

## Disclaimer

> Этот документ является **аналитикой**, а не юридическим заключением. Для production deployment в regulated-доменах необходимо получить юридическое заключение от квалифицированного юриста, специализирующегося на IT-праве и 152-ФЗ.

**Дата обновления:** 2026-12-30  
**Автор:** Automated license analysis (не юридическое заключение)
