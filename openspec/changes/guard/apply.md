## Миграции
- [ ] enable-guard-shadow: включить guard в shadow-mode (logs only) (config/guard.json)
- [ ] Rollback: переключить `mode` на `disabled` в конфиге

## Feature Flags
| Flag | Default | TTL | Связанный FR | Связанный TM |
|---|---|---|---|---|
| guard.pii.block | false | 30d | FR-001 | TM-001 |
| guard.injection.block | false | 30d | FR-002 | TM-002 |
| guard.audit.hashchain | true | 90d | FR-004 | TM-003 |

## Canary Deployment
1. Shadow-mode 7 дней, анализ логов
2. Включить blocking для injection на 10% трафика
3. Расширить до 100%, затем включить PII-blocking

## Rollback Plan
1. Флаг `guard.injection.block=false`
2. Флаг `guard.pii.block=false`
3. При необходимости — `mode=disabled`
