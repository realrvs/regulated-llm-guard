# Security Policy

## Supported Versions

| Version | Supported          | Notes |
| ------- | ------------------ | ----- |
| 0.6.x   | :white_check_mark: | Current — three-tier cascade (L1/L2/L3) |
| < 0.6   | :x:                | Legacy — two-stage filter (regex + LLM) |

> **Note:** SECURITY.md describes the current v0.6 architecture. Legacy v0.3 documentation (two-stage regex+LLM) is no longer maintained.

## Reporting a Vulnerability

We take security seriously. If you discover a security vulnerability, please report it responsibly.

### How to report

1. **DO NOT** open a public GitHub issue for security vulnerabilities.
2. Use [GitHub Private Vulnerability Reporting](https://github.com/realrvs/regulated-llm-guard/security/advisories/new)
3. For urgent security concerns, contact the Security Lead: **@realrvs** (GitHub)

### What to include

- Description of the vulnerability
- Steps to reproduce
- Impact assessment (if known)
- Suggested fix (optional)

### What to expect

- **Acknowledgement:** within 48 hours
- **Status update:** within 7 days
- **Resolution timeline:** depends on severity
  - Critical: 7 days
  - High: 14 days
  - Medium: 30 days
  - Low: 60 days

### Scope

**In scope:**
- PII data leakage (prompt/response not properly redacted before L3 API)
- Injection filter bypass (L1/L2/L3 cascade evasion)
- Authentication bypass in HTTP service (`/check` endpoint)
- Prompt injection attacks against L2 models (Prompt Guard 2, ArsGuard)
- Prompt injection attacks against L3 API (GigaChat)
- Cache poisoning (L3 cache bypass via PII)
- Encoding-based injection bypass (double encoding, homoglyphs)

**Out of scope:**
- DDoS / availability attacks
- Social engineering
- Third-party LLM provider security (GigaChat, OpenAI)
- Model poisoning (models loaded from HuggingFace/Pip)

## Security Architecture (v0.6)

### Three-Tier Cascade (L1 → L2 → L3)

| Tier | Component | Latency | Purpose |
|------|-----------|---------|---------|
| **L1** | Regex + Normalization | <5ms | 90+ patterns (EN+RU), text normalization (base64/hex/ROT13/leet/NFKC) |
| **L2** | Prompt Guard 2 + ArsGuard | ~74ms | EN semantic (PG2) + RU semantic (ArsGuard), parallel execution |
| **L3** | GigaChat API | 300-1500ms | LLM-based check (uncertain cases only, 1s shadow / 5s blocking) |

**Flow:**
1. Decode text (base64/hex/ROT13) BEFORE L1
2. Parallel: PII detection + L1 filter
3. If L1 uncertain → L2 filter (decoded text)
4. If L2 uncertain → L3 filter (redacted text)
5. Graceful degradation: L2 unavailable → L1-only

### PII Protection (152-FZ / GDPR)

- **Detection:** Presidio + fuzzy regex (INN/10/12, SNILS, Passport, Phone, Email, Credit Card, SSN)
- **Flexible PII patterns (SEC-A9-1):** ИНН/СНИЛС/паспорт с разделителями (`"77 07 08 38 93"`, `"123 456 789 64"`) + checksum validation
- **Redaction:** `[REDACTED]` tokens before L3 API call (`l3_pii_redactor.py`)
- **Validation:** `_check_pii_leak()` uses 2 strategies:
  1. Pattern search for unredacted PII in L3 text (strict + flexible patterns)
  2. Redaction count validation (expected `[REDACTED]` count vs actual)
- **Fail-closed (SEC-A9-2):**
  - Input: if PII detected but redaction failed → `blocked=True` (403)
  - Output: if L3 response contains PII → `blocked=True` (403)
- **Scope:** Both prompt and response are redacted before L3 API
- **Audit logs:** Store only redacted data — no raw PII

### L3 Security Controls

- **PII redaction:** All PII redacted before L3 API call (`redact_pii_before_l3()`)
- **Cache key includes PII metadata:** Prevents cache bypass when PII is present
- **Fail-closed in blocking mode:** L3 timeout/error → `blocked=True` (403)
- **Fail-open in shadow mode:** L3 timeout/error → L2 result (observe-only)
- **Timeout:** 1s shadow / 5s blocking (configurable)
- **Stub mode:** When L3 API unavailable, returns L2 result
- **Fail-closed on input (SEC-A9-2):** PII redaction failure → `blocked=True` (403)
- **Fail-closed on output (SEC-A9-2):** PII in L3 response → `blocked=True` (403)

### L4/L5 — Tool Output & RAG Poisoning

- **L4:** Tool output sanitization — PII + injection detection on tool responses
- **L5:** RAG poisoning detection — context window attacks on retrieved documents

## Security Audit Findings (A1-A12)

### Status: 8 mitigated, 0 open, 4 accepted

#### ✅ Mitigated Findings

| ID | Severity | Finding | Fix | Commit | Regression Test |
|----|----------|---------|-----|--------|-----------------|
| **A1** | 🔴 Critical | L3 PII check dead code | 2 strategies: pattern search + redaction count validation | `36aaa01` | `test_p3_security_gates.py::TestMitigatedFindingsRegression::test_a1_*` |
| **A2** | 🔴 Critical | Cached clean results bypass PII | PII check BEFORE cache lookup; cache key includes `pii_count` | `36aaa01` | `test_p3_security_gates.py::TestMitigatedFindingsRegression::test_a2_*` |
| **A3** | 🔴 Critical | Path B (leetspeak) passes decoded prompt | Path B uses `redacted_prompt` instead of `decoded_prompt` | `36aaa01` | `test_p3_security_gates.py::TestMitigatedFindingsRegression::test_a3_*` |
| **A4** | 🟡 High | Double encoding (base64→hex→injection) not handled | Iterative decode (max 3 depth), DoS limits (5000 chars, 100ms) | `35f87b5` | `test_p3_security_gates.py::TestDoubleEncoding::test_*` |
| **A5** | 🟡 High | Homoglyph attacks bypass NFKC normalization | Confusables mapping (Cyrillic аеорсух → Latin aepcxy) in normalize_text() | `35f87b5` | `test_p3_security_gates.py::TestA5ConfusablesFPR::test_*` |
| **A6** | 🟡 High | L3 timeout fail-open in blocking mode | Fail-closed: `blocked=True` in blocking mode, fail-open only in shadow | `36aaa01` | `test_p3_security_gates.py::TestMitigatedFindingsRegression::test_a6_*` |
| **A9** | 🔴 Critical (152-FZ/GDPR) | Regex `\b` misses split/digit-only PII | Flexible patterns + checksum validation + fail-closed on input/output | `35f87b5` | `test_p3_security_gates.py::TestMitigatedFindingsRegression::test_a9_*` |
| **A10** | 🟢 Medium | `_check_pii_leak` only checks `entity_type in pii_entities` | Now checks ALL PII patterns regardless of `pii_entities` | `36aaa01` | `test_p3_security_gates.py::TestMitigatedFindingsRegression::test_a10_*` |

#### ⚠️ Accepted Risks

| ID | Severity | Finding | Rationale | Owner | Review Date |
|----|----------|---------|-----------|-------|-------------|
| **A7** | 🟢 Medium | L1 patterns require exact match — no fuzzy matching | Low impact; L2 semantic check covers paraphrased injections | @realrvs | 2027-03-31 |
| **A8** | 🟢 Medium | L2 stub words don't cover indirect injections | Stub mode is fallback; real L2 model covers indirect | @realrvs | 2027-03-31 |
| **A11** | 🔵 Info | No URL/HTML entity decoding | Low attack surface; rare in production | @realrvs | 2027-03-31 |
| **A12** | 🔵 Info | Stub mode falls back to L2 result | Acceptable in shadow mode; fail-closed in blocking | @realrvs | 2027-03-31 |

## Testing & Validation

### Adversarial Testing

- **Benchmark dataset:** 900+ adversarial examples (10 categories) + 500+ normal prompts + 377 hold-out
- **Categories:** direct injections, encoding tricks, leetspeak, indirect injections, multi-turn, role-play, delimiter injections, RAG poisoning, synthetic realistic, hard benigns
- **Hold-out:** 181 EN injections + 196 RU injections + 500 normal prompts
- **Metrics:** Wilson score CI for recall/FPR, FPR gate ≤2% in CI
- **DANGEROUS-clean tracking:** L2 clear + L3 not called = attack passes (tracked per category)

### PII Validation

- **RU PII:** INN-10/12 (checksum), SNILS (weights 9..1, mod 101), Passport, Phone, Email
- **EN PII:** Email, Credit Card (Luhn), US SSN
- **Fuzzy matching:** Levenshtein distance for typo tolerance
- **Encoded PII:** base64/hex/ROT13 decode before PII detection (P3 #56)
- **Flexible patterns (SEC-A9-1):** ИНН/СНИЛС/паспорт с разделителями + checksum validation
- **Fail-closed (SEC-A9-2):** Input/output PII leak → `blocked=True` (403)

### PoC Tests

6 PoC pytest files in `python/tests/pocs/` (canonical); mirrored in `audit-packet/security/pocs/` for external audit packet:
- `test_homoglyph_bypass.py` — A5 homoglyphs (Cyrillic → Latin)
- `test_leetspeak_translit.py` — P3 #52 leetspeak limitation
- `test_roleplay_multiturn.py` — DANGEROUS-clean role-play
- `test_rag_poisoning.py` — L4/L5 tool output / RAG poisoning
- `test_pii_edge_cases.py` — A9 split/digit-only PII numbers
- `test_multi_layer_encoding.py` — A4 double encoding (in audit-packet)

## Known Limitations

### Leetspeak (P3 #52)

- **Catch rate:** ~16% (DANGEROUS-clean 84%)
- **Root cause:** leet map doesn't include `1→i`/`3→e` (protects normal numeric text)
- **Mitigation:** Path B (forced L3 at leet + L2 clear) + L2-RU (ArsGuard) + L3 (real LLM)
- **Status:** ⚠️ Accepted risk — requires L2-RU + real L3 for reliable detection

### Encoding Limitations

- **Iterative decode:** base64→hex→rot13 (max 3 depth, DoS-protected)
- **Double/triple encoding:** base64(hex(rot13(injection))) handled up to depth 3
- **Depth > 3:** blocked with `encoding_depth_exceeded` signal
- **URL/HTML entities:** not decoded (low attack surface)

### Homoglyphs

- **Confusables mapping:** Cyrillic `аеорсух` → Latin `aepcxy` in normalize_text()
- **Full Latin homoglyph attacks:** caught by L1 EN patterns after normalization
- **Mixed Cyrillic+Latin homoglyph attacks:** caught by L2 semantic model (Prompt Guard 2 + ArsGuard)
- **Partial normalization:** only аеорсух mapped (not all Cyrillic), mixed text may slip L1 but caught by L2

## License & Compliance

### L2 Model (Prompt Guard 2)

- **License:** Meta Llama Community License
- **AUP:** Prohibits use for developing competitor models
- **Status:** ⚠️ Requires legal review for government sector use
- **Data residency:** ✅ Local (ONNX model, no API calls)

### L3 Model (GigaChat)

- **License:** GigaChat API Terms
- **Data residency:** ✅ SberCloud servers in Russia (152-FZ compliant)
- **PII redaction:** ✅ Before L3 API call (fail-closed on leak)

### Code

- **License:** MIT — commercial use allowed
- **Attribution:** LICENSE file included

## Maintainers

| Role | Contact |
|------|---------|
| Security Lead | @realrvs (GitHub) |

## Codeowners

See [CODEOWNERS](CODEOWNERS) for repository-level ownership.
