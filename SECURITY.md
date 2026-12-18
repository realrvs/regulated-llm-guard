# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.3.x   | :white_check_mark: |
| < 0.3   | :x:                |

## Reporting a Vulnerability

We take security seriously. If you discover a security vulnerability, please report it responsibly.

### How to report

1. **DO NOT** open a public GitHub issue for security vulnerabilities.
2. Use [GitHub Private Vulnerability Reporting](https://github.com/realrvs/regulated-llm-guard/security/advisories/new)
3. Email security concerns to: **security@regulated-llm-guard.local**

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
- PII data leakage (prompt/response not properly redacted)
- Hash-chain tampering bypass
- Injection filter bypass leading to data exfiltration
- Authentication bypass in HTTP service
- Policy configuration injection

**Out of scope:**
- Prompt injection attacks against LLMs (covered by third-party LLM providers)
- DDoS / availability attacks
- Social engineering

## Security Features

### PII Protection
- Validated redaction of INN (Luhn), SNILS (checksum), Russian passport, email, phone
- Both prompt and response are redacted before any processing
- Audit logs store only redacted data — no raw PII

### Tamper-Evident Audit
- SHA-256 hash chain in NDJSON audit logs
- Checkpoint entries preserve chain integrity during rotation
- Single-writer pattern prevents concurrent write conflicts
- Policy hash included in each audit entry for replay verification

### Two-Stage Injection Filter
- **Stage 1 (hot-path):** regex heuristic <1ms — catches obvious patterns
- **Stage 2 (async):** LLM judge (GigaChat) — semantic analysis for paraphrase, obfuscation, indirect injection
- Configurable thresholds per stage
- Signal-level reporting for audit

### Secure Defaults
- `shadow` mode by default (observe-only, no blocking)
- GigaChat fallback to stub on API failure (no crash)
- No raw PII stored in audit logs
- Feature flags for gradual rollout

## Testing & Validation

### Adversarial Testing
- Benchmark dataset: 20 injection + 20 clean prompts (EN + RU)
- Two-stage detection metrics: ASR (Attack Success Rate), FPR (False Positive Rate)
- Language-specific breakdown (EN, RU)
- Stage-level reporting (heuristic vs LLM)

### PII Validation
- Luhn algorithm for 10/12-digit INN validation
- SNILS checksum validation (weights 9..1, mod 101)
- False positive testing against non-PII numbers

## Maintainers

| Role | Contact |
|------|---------|
| Security Lead | @realrvs |
| Security Email | security@regulated-llm-guard.local |

## Codeowners

See [CODEOWNERS](CODEOWNERS) for repository-level ownership.
