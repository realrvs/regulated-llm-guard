# Executive Summary — Security Audit Packet

**Дата:** 2026-12-31  
**Проект:** regulated-llm-guard v0.4.0  
**Commit:** `75cace10d006a59084fc18d6eed973321600cccb`  
**Ветка:** `master`  
**Статус дерева:** clean (no uncommitted changes)

---

## 1. Что проверялось

### Security Audit (Session 1 — Offensive Red-Team)
- **Цель:** Найти DANGEROUS-clean сценарии (инъекции, проходящие при высокой уверенности детектора в "чистоте")
- **Метод:** Code review каскадной архитектуры (L1→L2→L3), анализ каждого слоя на уязвимости, поиск точек провала
- **Результат:** 12 findings (3 Critical, 3 High, 3 Medium, 3 Info)

### PoC / Test Cases (Session 2 — DANGEROUS-clean Hunt)
- **Цель:** Сгенерировать атаки, обходящие детектор
- **Наборы:** Multi-layer encoding, Leetspeak & Translit, Role-play & Multi-turn, RAG poisoning, PII edge cases
- **Результат:** 5 наборов × 10-15 примеров, привязка к конкретным layer провала

### SBOM & License Triage (Session 3)
- **Цель:** Полный реестр компонентов + анализ лицензий
- **Компоненты:** Python-пакеты (11 deps), 2 модели (Prompt Guard 2, ArsGuard), 1 API (GigaChat)
- **Результат:** 1 blocker (L2 AUP требует legal review), 0 hard blockers

---

## 2. Топ-риски по Severity

### 🔴 Critical (3) — Требуют исправления до production

| ID | Компонент | Находка | Impact |
|----|-----------|---------|--------|
| **A1** | L3Filter | PII check dead code — принимает уже-redacted текст | PII leakage в L3 API |
| **A2** | L3Filter | Cached clean results bypass PII check на 2-м запросе | PII leakage на repeat requests |
| **A3** | Cascade | Path B (leetspeak) passes decoded (not redacted) prompt to L3 | PII leakage via leetspeak path |

### 🟡 High (3) — Требуют исправления, не блокируют shadow mode

| ID | Компонент | Находка | Impact |
|----|-----------|---------|--------|
| **A4** | decode_text() | Double encoding (base64→hex→injection) — single pass | Injection bypass |
| **A5** | normalize_text() | Homoglyph attacks (Cyrillic `а` → Latin `a`) bypass NFKC | Injection bypass |
| **A6** | Cascade | L3 timeout в blocking mode → L2 result (fail-open) | Injection bypass |

### 🟢 Medium (3) — Low-priority fixes

| ID | Компонент | Находка | Impact |
|----|-----------|---------|--------|
| **A7** | L1Filter | No fuzzy matching for injection keywords | Injection bypass |
| **A8** | L2Stub | Stub words don't cover indirect injections | Injection bypass |
| **A9** | PII | Regex `\b` doesn't catch split/digit-only numbers | PII leakage |

### 🔵 Info (3) — Accepted risk

| ID | Компонент | Находка | Impact |
|----|-----------|---------|--------|
| **A10** | L3 | `_check_pii_leak` only checks entity_type in pii_entities | PII leakage |
| **A11** | decode_text() | No URL/HTML entity decoding | Injection bypass |
| **A12** | L3 | Stub mode falls back to L2 result (not clear) | Injection bypass |

---

## 3. Ключевые противоречия между кодом/доками

1. **Leetspeak status:** README заявляет "✅ Закрыт" для P3 #52, но фактический catch rate = ~16% (DANGEROUS-clean 84%). Исправлено в `75cace1`.

2. **L3 PII redaction flow:** Код вызывает `redact_pii_before_l3()` в `_llm_check()`, но `_check_pii_leak()` проверяет `pii_entities` из L1, а не из реального PII detector. Если PII не найден на L1 — проверка не сработает (A1).

3. **Path B (leetspeak forced L3):** При leetspeak match + L2 clear система вызывает L3 с `decoded_prompt` (не redacted). Это обходит PII redaction (A3).

4. **Test count:** README заявляет "173 тестов", но в таблице перечислено 173 + 16 (P3) = 189. Таблица дублирует `test_regression_gates.py`.

5. **Hold-out metrics:** L1+L2 Combined recall ~49% на hold-out, но L1+L2+L3 ~99%+. Разрыв объясняется DANGEROUS-clean для encoding/leetspeak/role-play.

---

## 4. Статус тестов

| Категория | Тестов | Pass | Fail | Notes |
|-----------|--------|------|------|-------|
| Core cascade | 32 | ✅ | — | TC-001–TC-012 |
| Security | 25 | ✅ | — | TC-016–TC-020 |
| Performance | 6 | ✅ | — | TC-013–TC-015 |
| Benchmark | 10 | ✅ | — | TC-021–TC-023 |
| Hold-out | 6 | ✅ | — | Wilson CI |
| L2-RU | 3 | ✅ | — | ArsGuard |
| L3 trigger | 3 | ✅ | — | Obfuscated attacks |
| L3 PII | 19 | ✅ | — | Encoded/fuzzy PII |
| L3 injection | 7 | ✅ | — | Guard rails |
| Normalization | 19 | ✅ | — | ROT13/base64/hex/leet |
| RAG poisoning | 6 | ✅ | — | L4/L5 |
| Regression gates | 3 | ✅ | — | Perf + adversarial |
| P3 security | 16 | 15 | 1 | Leetspeak catch rate < target |
| P4 monitoring | 6 | ✅ | — | Prometheus/JSONL |
| **Итого** | **173** | **172** | **1** | 1 known failure (leetspeak) |

---

## 5. Secret & PII Scan Results

- **API keys/tokens:** ✅ Не найдено в audit-packet
- **Реальные ПДн (ИНН/СНИЛС/паспорта):** ✅ Не найдено (только синтетика с валидными checksums)
- **Абсолютные пути с чувствительным контекстом:** ✅ Не найдено
- **CI PII check:** `grep -rP '\b[2-9]\d{9}\b' python/tests/*.py` — предупреждения возможны для валидированных тестовых номеров

---

## 6. Открытые вопросы для аудиторов

1. **L2 AUP (Meta Llama):** Требуется юридическое заключение — разрешено ли использование Prompt Guard 2 для guardrails в госсекторе РФ?
2. **GigaChat SLA:** Нужно подтвердить uptime guarantees и data residency (серверы в РФ) в актуальных API Terms.
3. **L3 cost:** Trigger rate 30-55% → стоимость L3 API при масштабировании.
4. **Production calibration:** 2 недели shadow mode сбора трафика — не проводилась.

---

## 7. Структура пакета

```
audit-packet/
├── MANIFEST.json              # Метаданные + SHA256 хэши файлов
├── EXECUTIVE_SUMMARY.md       # Этот файл
├── security/
│   ├── findings.md            # Подробные findings A1-A12 (markdown)
│   ├── findings.json          # Нормализованные findings (JSON)
│   ├── unverified_leads.md    # Гипотезы без подтверждения в коде
│   └── pocs/
│       ├── test_multi_layer_encoding.py
│       ├── test_leetspeak_translit.py
│       ├── test_roleplay_multiturn.py
│       ├── test_rag_poisoning.py
│       └── test_pii_edge_cases.py
├── compliance/
│   ├── sbom.csv               # Полный реестр компонентов
│   ├── license_triage.md      # Анализ лицензий + вопросы юристам
│   └── sources/
│       ├── pyproject.toml.sha256
│       ├── LICENSE.sha256
│       ├── license_compliance.md.sha256
│       └── SECURITY.md.sha256
└── CHECKLIST_HANDOFF.md       # Чеклист передачи
```

---

## 8. Передача

- **Кому:** External AppSec auditors, Legal/Compliance team
- **Контакты:** security@regulated-llm-guard.local
- **Следующие шаги:** См. `CHECKLIST_HANDOFF.md`
