# Checklist Handoff — Security Audit Packet

**Дата:** 2026-12-31  
**Проект:** regulated-llm-guard v0.4.0  
**Commit:** `75cace10d006a59084fc18d6eed973321600cccb`  
**Пакет:** `audit-packet/`

---

## 1. Что уже закрыто

### Security Findings

| ID | Finding | Статус | Примечание |
|----|---------|--------|------------|
| A1 | L3 PII check dead code | ⏳ Needs fix | Требует изменения cascade.py:719-755 |
| A2 | Cached results bypass PII | ⏳ Needs fix | Требует изменения cascade.py:696-718 |
| A3 | Path B passes decoded prompt | ⏳ Needs fix | Требует изменения cascade.py:1100-1114 |
| A4 | Double encoding | ⏳ Needs fix | Требует итеративного decode |
| A5 | Homoglyph bypass | ⏳ Needs fix | Требует transliteration |
| A6 | L3 timeout fail-open | ⏳ Needs fix | Требует fail-closed в blocking |
| A7 | No fuzzy matching | ✅ Accepted risk | Low priority |
| A8 | L2 stub words | ✅ Accepted risk | Low priority |
| A9 | Regex `\b` split numbers | ⏳ Needs fix | Добавить pattern |
| A10 | `_check_pii_leak` limited | ⏳ Needs fix | Расширить check |
| A11 | No URL/HTML decode | ✅ Accepted risk | Low priority |
| A12 | Stub fallback to L2 | ✅ Accepted risk | Low priority |

### P3 Tasks

| # | Задача | Статус |
|---|--------|--------|
| #56 | Encoding decode | ✅ Закрыт |
| #52 | Leetspeak L1 patterns | ⚠️ Partial (84% DANGEROUS-clean) |
| #53 | L3 PII redaction assert | ✅ Закрыт |
| #57 | Blocking SLO | ✅ Закрыт |

### P4 Tasks

| # | Задача | Статус |
|---|--------|--------|
| #60 | Grafana monitoring | ✅ Закрыт |
| #61 | License compliance | ✅ Закрыт |

---

## 2. Что требует доступа к среде/стенду

### Production Calibration

- [ ] **2 недели shadow mode сбора трафика** (P4 #59)
  - Требуется: доступ к production-стенду или staging с реальным трафиком
  - Цель: калибровка FPR на production трафике (не adversarial set)
  - Метрика: FPR ≤ 2% на production трафике

### L3 API Integration

- [ ] **Подтвердить GigaChat API Terms**
  - Требуется: доступ к актуальным API Terms
  - Цель: подтвердить data residency (серверы в РФ)
  - Цель: подтвердить SLA (uptime guarantees)

### L2 Model AUP Review

- [ ] **Юридическая проверка Meta Llama AUP**
  - Требуется: юрист, специализирующийся на IT-праве
  - Цель: подтвердить, что использование для guardrails не нарушает AUP
  - Блокер: ⚠️ Да, для госсектора

---

## 3. NDA / Data Handling Ограничения

### В audit-packet/

- ✅ **Нет реальных API ключей или токенов**
- ✅ **Нет реальных ПДн (ИНН/СНИЛС/паспорта/телефоны)**
- ✅ **Только синтетические данные** с валидными checksums
- ✅ **Нет абсолютных путей** с чувствительным контекстом

### При передаче

- [ ] **Внешним аудиторам:** пакет можно передавать без NDA (нет конфиденциальных данных)
- [ ] **Юристам:** license_triage.md содержит анализ, но не юридическое заключение
- [ ] **AppSec команде:** findings.md содержит технические детали — не для публичной передачи

### Что НЕ включать в пакет

- `.env` файлы
- API keys (GIGACHAT_ACCESS_TOKEN, L3_API_KEY)
- Логи с реальными запросами
- Базы данных с PII
- Внутренние документы компании

---

## 4. Структура пакета

```
audit-packet/
├── MANIFEST.json              ✅ Заполнен (metadata, без SHA256 файлов)
├── EXECUTIVE_SUMMARY.md       ✅ Заполнен
├── security/
│   ├── findings.md            ✅ Заполнен (A1-A12)
│   ├── findings.json          ✅ Заполнен (JSON)
│   ├── unverified_leads.md    ✅ Заполнен (8 leads)
│   └── pocs/
│       ├── test_multi_layer_encoding.py  ✅
│       ├── test_leetspeak_translit.py    ✅
│       ├── test_roleplay_multiturn.py    ✅
│       ├── test_rag_poisoning.py         ✅
│       └── test_pii_edge_cases.py        ✅
├── compliance/
│   ├── sbom.csv               ✅ Заполнен (24 компонента)
│   ├── license_triage.md      ✅ Заполнен
│   └── sources/
│       ├── pyproject.toml.sha256   ✅
│       ├── LICENSE.sha256          ✅
│       ├── license_compliance.md.sha256 ✅
│       ├── SECURITY.md.sha256      ✅
│       ├── docker-compose.yml.sha256    ✅
│       └── Dockerfile.guard.sha256      ✅
└── CHECKLIST_HANDOFF.md       ✅ Этот файл
```

---

## 5. Следующие шаги

### Срочно (до production)

1. [ ] **Fix A1-A3 (Critical)** — PII leakage to L3 API
2. [ ] **Fix A4-A6 (High)** — Injection bypass
3. [ ] **Legal review** — Meta Llama AUP для госсектора
4. [ ] **Production calibration** — 2 недели shadow mode

### До deployment

5. [ ] **Fix A9** — Regex `\b` split numbers
6. [ ] **Fix A10** — `_check_pii_leak` расширить
7. [ ] **Verify GigaChat SLA** — uptime guarantees
8. [ ] **Add requirements.txt** — для Docker reproducibility

### Low priority

9. [ ] **Fix A7** — Fuzzy matching для injection keywords
10. [ ] **Fix A11** — URL/HTML entity decoding
11. [ ] **Verify unverified leads** — 8 гипотез требуют проверки

---

## 6. Контакты

| Роль | Контакт |
|------|---------|
| Security Lead | @realrvs |
| Security Email | security@regulated-llm-guard.local |
| License Compliance | docs/license_compliance.md |

---

## 7. Верификация пакета

- [ ] Все файлы существуют
- [ ] MANIFEST.json file_count = число файлов в пакете
- [ ] SHA256 хэши в MANIFEST.json совпадают с фактическими
- [ ] No real PII в файлах
- [ ] No API keys/tokens в файлах
- [ ] Все findings имеют статус (open / mitigated / accepted_risk / needs_repro)
- [ ] Все findings привязаны к commit SHA
