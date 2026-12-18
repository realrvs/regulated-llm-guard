# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.2.x   | :white_check_mark: |
| < 0.2   | :x:                |

## Reporting a Vulnerability

We take security seriously. If you discover a security vulnerability, please report it responsibly.

### How to report

1. **DO NOT** open a public GitHub issue for security vulnerabilities.
2. Email security concerns to: **security@regulated-llm-guard.local**
3. Alternatively, use [GitHub Private Vulnerability Reporting](https://github.com/realrvs/regulated-llm-guard/security/advisories/new)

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

The following are in scope:
- PII data leakage (prompt/response not properly redacted)
- Hash-chain tampering bypass
- Injection filter bypass leading to data exfiltration
- Authentication bypass in HTTP service

The following are out of scope:
- Prompt injection attacks against LLMs (covered by third-party LLM providers)
- DDoS / availability attacks
- Social engineering

## Security Features

### PII Protection
- Validated redaction of INN (Luhn), SNILS (checksum), Russian passport, email, phone
- Both prompt and response are redacted before any processing

### Tamper-Evident Audit
- SHA-256 hash chain in NDJSON audit logs
- Checkpoint entries preserve chain integrity during rotation
- Single-writer pattern prevents concurrent write conflicts

### Injection Filter
- Heuristic-based detection with configurable threshold
- English and Russian injection patterns
- Signal-level reporting for audit

### Secure Defaults
- `shadow` mode by default (observe-only, no blocking)
- GigaChat fallback to stub on API failure (no crash)
- No raw PII stored in audit logs
