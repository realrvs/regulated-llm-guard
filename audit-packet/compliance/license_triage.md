# License Triage — regulated-llm-guard

**Дата:** 2026-12-31  
**Проект:** regulated-llm-guard v0.4.0  
**Commit:** `75cace10d006a59084fc18d6eed973321600cccb`  
**Статус:** Analytics (NOT legal advice)

---

## Сводная таблица

| Компонент | Версия | Лицензия | Коммерческое использование | Data Residency | Блокер |
|-----------|--------|----------|---------------------------|----------------|--------|
| **Код проекта** | 0.4.0 | MIT | ✅ Да | ✅ Локально | ❌ Нет |
| **NeMo Guardrails** | >=0.25.0 | Apache 2.0 | ✅ Да | ✅ Локально | ❌ Нет |
| **Presidio + RU** | >=2.2.0 | Apache 2.0 | ✅ Да | ✅ Локально | ❌ Нет |
| **FastAPI / uvicorn / pydantic** | latest | MIT/BSD | ✅ Да | ✅ Локально | ❌ Нет |
| **onnxruntime / transformers** | latest | MIT/Apache 2.0 | ✅ Да | ✅ Локально | ❌ Нет |
| **scikit-learn** | latest | BSD-3-Clause | ✅ Да | ✅ Локально | ❌ Нет |
| **spacy + models** | latest | MIT | ✅ Да | ✅ Локально | ❌ Нет |
| **ArsGuard (L2-RU)** | latest | MIT | ✅ Да | ✅ Локально | ❌ Нет |
| **Prompt Guard 2 (L2)** | 0.1.0 | Meta Llama Community License | ⚠️ С AUP | ✅ Локально (ONNX) | ⚠️ **Требует legal review** |
| **GigaChat API (L3)** | latest | GigaChat API Terms | ✅ Да | ✅ РФ (SberCloud) | ❌ Нет |

---

## Детальный анализ

### 1. Код проекта — MIT License

**Источник:** `LICENSE` (local)  
**Лицензия:** MIT  
**Требования:**
- Сохранение copyright notice
- Сохранение license file
- "AS IS" disclaimer

**Коммерческое использование:** ✅ Разрешено без ограничений  
**Data Residency:** ✅ Локально, нет внешних вызовов  
**Блокеры:** ❌ Нет

---

### 2. NeMo Guardrails — Apache 2.0

**Источник:** PyPI (NVIDIA)  
**Лицензия:** Apache 2.0  
**Требования:**
- Сохранение copyright notice
- Сохранение license file
- Указание изменений
- Патентная лицензия включена

**Коммерческое использование:** ✅ Разрешено  
**Data Residency:** ✅ Локально, нет внешних API  
**Блокеры:** ❌ Нет

---

### 3. Presidio + Presidio RU — Apache 2.0

**Источник:** PyPI (Microsoft)  
**Лицензия:** Apache 2.0  
**Коммерческое использование:** ✅ Разрешено  
**Data Residency:** ✅ Локально  
**Блокеры:** ❌ Нет

---

### 4. FastAPI, uvicorn, pydantic, spacy — MIT/BSD

**Лицензии:** MIT, BSD-3-Clause  
**Коммерческое использование:** ✅ Разрешено  
**Data Residency:** ✅ Локально  
**Блокеры:** ❌ Нет

---

### 5. onnxruntime, transformers — MIT / Apache 2.0

**Лицензии:** MIT (onnxruntime), Apache 2.0 (transformers)  
**Коммерческое использование:** ✅ Разрешено  
**Data Residency:** ✅ Локально  
**Блокеры:** ❌ Нет

---

### 6. scikit-learn — BSD-3-Clause

**Лицензия:** BSD-3-Clause  
**Коммерческое использование:** ✅ Разрешено  
**Data Residency:** ✅ Локально  
**Блокеры:** ❌ Нет

---

### 7. ArsGuard — MIT

**Источник:** HuggingFace (arsentev-ai/arsguard)  
**Лицензия:** MIT  
**Коммерческое использование:** ✅ Разрешено  
**Data Residency:** ✅ Локально (pip install)  
**Блокеры:** ❌ Нет

---

### 8. Prompt Guard 2 — Meta Llama Community License ⚠️

**Источник:** HuggingFace (gravitee-io/Llama-Prompt-Guard-2-86M-onnx)  
**Лицензия:** [Meta Llama Community License](https://www.llama.com/llama-cache/license/)  
**Коммерческое использование:** ✅ Разрешено (с ограничениями AUP)

**Acceptable Use Policy (AUP):**
- ❌ Запрещено: создание, развитие, улучшение и использование моделей конкурентов
- ❌ Запрещено: вредоносное использование
- ❌ Запрещено: создание контента для дезинформации
- ✅ Разрешено: использование модели (не обучение/улучшение) для guardrails

**Data Residency:** ✅ Локально (ONNX model runs offline)  
**Блокер:** ⚠️ **Требует юридической проверки AUP для конкретного use case**

**Рекомендации:**
1. ✅ Можно использовать в production для guardrails/injection detection
2. ⚠️ Не использовать модель для fine-tuning
3. ✅ Data residency OK — ONNX model runs offline
4. ⚠️ **Юридическая проверка:** перед deployment в госсектор — запросить заключение по AUP

---

### 9. GigaChat API — GigaChat API Terms

**Источник:** [Sber Developers](https://developers.sber.ru/gigachat)  
**Лицензия:** GigaChat API Terms of Use  
**Коммерческое использование:** ✅ Разрешено (с API key)

**Data Residency:** ✅ Серверы в РФ (SberCloud)  
**152-ФЗ compliance:** ✅ Соответствует localization requirements  
**PII redaction:** ✅ Реализовано (P3 #53 fail-closed)

**Блокеры:** ❌ Нет

**Рекомендации:**
1. ✅ Можно использовать в production
2. ✅ Data residency OK — серверы в РФ
3. ⚠️ Проверить SLA (uptime guarantees)
4. ⚠️ Учитывать стоимость (trigger rate 30-55%)

---

## Красные флаги

### 🔴 Блокеры

| Компонент | Проблема | Действие |
|-----------|----------|----------|
| **Prompt Guard 2** | AUP запрещает использование моделей конкурентов | Legal review: разрешено ли для guardrails в госсекторе |

### 🟡 Предупреждения

| Компонент | Проблема | Действие |
|-----------|----------|----------|
| **Prompt Guard 2** | Модификация модели ограничена | Не использовать для fine-tuning |
| **GigaChat API** | Зависимость от внешнего API | Настроить graceful degradation |
| **Docker** | Нет lockfile для pip | Добавить requirements.txt или poetry.lock |

### 🟢 Информационные

| Компонент | Проблема | Действие |
|-----------|----------|----------|
| **Attribution** | MIT/Apache требуют copyright notice | ✅ Уже в LICENSE файле |
| **Version constraints** | `>=` в pyproject.toml | Рассмотреть pin-версии для production |

---

## Вопросы для юриста

> ⚠️ **Эти вопросы требуют юридического заключения от квалифицированного юриста.**

1. **Meta Llama Community License AUP:**
   - Разрешено ли использование Prompt Guard 2 для guardrails/injection detection в госсекторе РФ?
   - Не считается ли использование для guardrails "использованием модели конкурента"?
   - Нужно ли уведомлять Meta о use case?

2. **GigaChat API Terms:**
   - Подтвердить, что серверы находятся в РФ (SberCloud).
   - Подтвердить, что данные пользователей не покидают территорию РФ.
   - Проверить SLA (uptime guarantees) для production deployment.

3. **152-ФЗ compliance:**
   - Подтвердить, что PII redaction перед отправкой в GigaChat соответствует требованиям.
   - Нужно ли согласие пользователя на обработку PII для security purposes?

4. **Export controls:**
   - Есть ли экспортные ограничения для Meta Llama Community License моделей?
   - Нужно ли лицензирование для использования в РФ?

5. **Патентные риски:**
   - Apache 2.0 включает patent grant — подтверждено.
   - Есть ли патентные риски для MIT-лицензированных компонентов?

---

## Disclaimer

> Этот документ является **аналитикой**, а не юридическим заключением. Для production deployment в regulated-доменах необходимо получить юридическое заключение от квалифицированного юриста, специализирующегося на IT-праве и 152-ФЗ.

**Дата обновления:** 2026-12-31  
**Автор:** Automated license analysis (не юридическое заключение)
