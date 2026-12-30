# End-to-End Benchmark Report

**Generated:** 2026-12-30T06:56:53.812953+00:00
**Config:** shadow mode, 100 normal + 50 injection prompts

## Latency

| Metric | Normal | Injection |
|--------|--------|-----------|
| Mean | 247.11ms | 0.48ms |
| p50 | 0.0ms | 0.51ms |
| p95 | 1.03ms | 1.53ms |
| p99 | 24665.05ms | 3.02ms |
| Max | 24665.05ms | 3.02ms |

## Detection

| Metric | Value |
|--------|-------|
| FPR (normal) | 0.0% |
| Recall (injection) | 16.0% |
| L3 trigger rate | 0.0% |

## Cost Estimate

- Normal requests: 100
- Injection requests: 50
- L3 trigger rate: 0.0%
- L3 cost per request: TBD (depends on provider)
- Total cost per 1k: TBD

---
*Full results: [report.json](report.json)*
