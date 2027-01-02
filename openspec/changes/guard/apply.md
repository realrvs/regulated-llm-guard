## Миграции
- [ ] enable-guard-python: миграция с PowerShell на Python FastAPI (python/server/app.py, python/configs/config.yml)
- [ ] enable-guard-observability: настройка Prometheus + Grafana + Loki + Tempo (docker-compose.yml)
- [ ] Rollback: `docker-compose down && docker-compose up -d` (старая PowerShell-версия)

## Feature Flags
| Flag | Default | TTL | Связанный FR | Связанный TM |
|---|---|---|---|---|
| guard.pii.block | false | 30d | FR-001 | TM-002 |
| guard.injection.block | false | 30d | FR-002 | TM-001 |
| guard.injection.llm | true | 30d | FR-002 | TM-001 |
| guard.observability.enabled | true | — | NFR-OBS-001 | — |

## Canary Deployment
1. Deploy canary 5% трафика (shadow-mode)
2. Monitor SLO canary vs baseline:
   - p95 latency ≤ 500ms
   - error rate ≤ 1%
   - PII-leak = 0
   - injection recall ≥ 90%
3. **Auto-rollback при degradation > 10% по любому SLO**
   - Trigger: alert в Grafana fires
   - Action: feature flag toggle → ротация pods → rollback deployment
4. Если canary stable 24h → 50% → 100%
5. Отключить feature flag для old code path

## Observability Verification
> Проверка, что сигналы из Observability Contract реально видны в выбранных бэкендах.

- [ ] В Prometheus видна метрика `http_server_request_duration_seconds_bucket{http_route="/check"}` (OBS-C-01)
- [ ] В Prometheus видна метрика `guard_pii_detected_total` с `pii_entities` labels (OBS-C-01)
- [ ] В Prometheus видна метрика `guard_injection_blocked_total` с `injection_engine` labels (OBS-C-01)
- [ ] В Loki есть логи с `event = "check_completed"` и `trace_id` для тестового запроса (OBS-C-01, OBS-C-02)
- [ ] В Loki есть логи с `event = "pii_redacted"` и `pii_entities` (OBS-C-04)
- [ ] В Loki есть логи с `event = "injection_detected"` и `signals` (OBS-C-01)
- [ ] В Tempo виден трейс, связанный с `trace_id` из HTTP `traceparent` (OBS-C-02)
- [ ] В Tempo span `guard.check` имеет атрибуты `prompt.length`, `pii.count`, `injection.blocked` (OBS-C-01, OBS-C-02)
- [ ] В Grafana dashboard видна гистограмма `http_server_request_duration_seconds` с p95 ≤ 500ms (OBS-C-03)
- [ ] В Grafana dashboard видны counters `guard_pii_detected_total` и `guard_injection_blocked_total` (OBS-C-01)
- [ ] Алерты срабатывают на тестовом сценарии (error rate > 1%) (OBS-C-03)
- [ ] `security.pii.redacted` audit-лог фиксируется при redaction (OBS-C-04)
- [ ] В логах/спанах нет сырых PII-значений (только `pii_entities`) (OBS-C-04)
- [ ] Retention policy соответствует NFR-SEC-003 (90 дней)

## Rollback Plan
1. Feature flag `guard.injection.block=false` — отключить blocking, оставить logging
2. Feature flag `guard.pii.block=false` — отключить PII-redaction, оставить logging
3. Feature flag `guard.injection.llm=false` — отключить LLM-based detection, оставить pattern matching
4. `docker-compose down && docker-compose up -d` — откат к предыдущей версии
5. `mode=disabled` — полный откат guard (только logging, без проверок)
