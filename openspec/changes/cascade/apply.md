## Миграции
- [ ] enable-cascade-l1: включить L1-only режим (regex) — immediate improvement
- [ ] enable-cascade-l2: включить L2 (Prompt Guard 2) — semantic detection
- [ ] enable-cascade-parallel: включить параллельное выполнение PII + L1
- [ ] enable-cascade-l3: включить L3 (LLM check) для uncertain cases
- [ ] enable-tool-surface-guard: включить защиту tool outputs
- [ ] Rollback: переключить `cascade_config.l2_enabled = false`, `cascade_config.l3_enabled = false`

## Feature Flags
| Flag | Default | TTL | Связанный FR | Связанный TM |
|---|---|---|---|---|
| cascade.l1.enabled | true | — | FR-001 | TM-001 |
| cascade.l2.enabled | true | 30d | FR-002 | TM-001, TM-008 |
| cascade.l3.enabled | true | 30d | FR-003 | TM-001, TM-003 |
| cascade.parallel.enabled | true | — | FR-004 | — |
| tool.surface.guard.enabled | true | 30d | FR-005, FR-008, FR-009 | TM-004, TM-006 |
| benchmark.fpr.gate.enabled | true | — | FR-007 | — |

## Canary Deployment
1. Deploy canary 5% трафика (L1-only mode)
2. Monitor SLO canary vs baseline:
   - p95 latency ≤ 100ms
   - error rate ≤ 1%
   - PII-leak = 0
   - injection recall ≥ 90%
3. **Auto-rollback при degradation > 10% по любому SLO**
   - Trigger: alert в Grafana fires
   - Action: feature flag toggle → ротация pods → rollback deployment
4. Если canary stable 24h → 50% → 100%
5. Отключить feature flag для old code path

## Rollback Plan
1. Feature flag `cascade.l3.enabled=false` — отключить LLM-проверку
2. Feature flag `cascade.l2.enabled=false` — отключить Prompt Guard, оставить L1
3. Feature flag `tool.surface.guard.enabled=false` — отключить tool surface protection
4. `docker-compose down && docker-compose up -d` — откат к предыдущей версии
5. `mode=disabled` — полный откат guard (только logging, без проверок)
