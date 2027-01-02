# ADR-004: Observability Stack — Prometheus + Grafana + Loki + Tempo
## Статус
Accepted
## Контекст
Система требует comprehensive observability для production-мониторинга: RED-метрики, structured logging, distributed tracing. Требуется выбор бэкендов для каждого типа сигналов. Связан с NFR-OBS-001…005, OBS-C-01…06.
## Решение
**OpenTelemetry как единый коллектор → разделение по бэкендам:**

| Тип сигнала | Backend | Collector |
|-------------|---------|-----------|
| Metrics | Prometheus | OTel Collector (prometheusreceiver) |
| Logs | Loki | OTel Collector (lokiexporter) |
| Traces | Tempo | OTel Collector (tempoexporter) |
| Visualization | Grafana | Unified dashboard |

**OTel Collector** — единая точка экспорта, маршрутизация по типам сигналов.

## Последствия
**Плюсы:**
- Единый стандарт (OTel) — нет vendor lock-in
- Grafana — unified dashboard для logs/metrics/traces
- Prometheus — industry standard для metrics
- Loki — lightweight для logs
- Tempo — lightweight для traces

**Минусы:**
- OTel Collector — дополнительный компонент для деплоя
- Настройка routing в OTel Collector — complexity

**Риски:**
- OTel Collector не установлен → **Митигация:** fallback на FileSystem JSONL
- Grafana не настроена → **Митигация:** Loki/Tempo имеют built-in UI

**Влияние на наблюдаемость:**
- Определяет колонку «Куда экспортируется» в Observability Contract
- Все сигналы маршрутизируются через OTel Collector

## Альтернативы
| Альтернатива | Отклонена | Причина |
|---|---|---|
| Datadog | Да | Vendor lock-in, cost |
| ELK Stack | Да | Heavy, high maintenance |
| Splunk | Да | Expensive, enterprise-only |
