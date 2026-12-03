# Observability: logs, metrics, health, alerts

## Logs
- Structured **JSON lines** in production (`LOG_JSON=true`), readable text locally. One line per HTTP request (method, path, status, duration) plus application events.
- Every line carries a **request id**: the gateway creates `X-Request-ID`, the API logs it and returns it, and the click event carries it to the worker. To trace one request: `docker compose logs backend worker | grep <request_id>`.
- Probe endpoints (`/livez`, `/readyz`, `/metrics`) are not logged, so logs stay useful.
- Docker rotates logs (10 MB × 5 files) in production so logs can't fill the disk.
- Next step: ship logs to Loki, ELK or CloudWatch; the JSON format is ready for it.

## Metrics (Prometheus)
Exposed at `/metrics` on every API replica and on the worker (`:9101`). The gateway returns 404 for `/metrics` publicly.

| Metric | Meaning |
|---|---|
| `http_requests_total{method,route,status}` | traffic and errors. `route` is the **template** (`/{code}`), never the raw path, to keep cardinality low |
| `http_request_duration_seconds` (histogram) | latency percentiles |
| `redirects_total{result}` | `cache_hit`, `cache_miss`, `not_found`, `disabled` |
| `rate_limited_total{rule}` | 429s per rule (login, shorten, ...) |
| `click_events_total{path}` | `queued` (normal) vs `direct` (Redis was down) |
| `worker_events_total{outcome}` | `processed`, `duplicate`, `retry`, `dead_lettered` |
| `click_stream_length` | queue backlog |

Useful queries:
```
sum(rate(http_requests_total[1m])) by (route)                                  # requests per second
sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))   # error ratio
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{route="/{code}"}[5m])))  # redirect p95
sum(rate(redirects_total{result="cache_hit"}[5m])) / sum(rate(redirects_total{result=~"cache_hit|cache_miss"}[5m]))  # cache hit ratio
max(click_stream_length)                                                       # backlog
```
Which to watch first (the "golden signals"): **traffic** (requests/s), **errors** (5xx ratio), **latency** (redirect p95), **saturation** (queue backlog, DB connections).

## Health checks
| Endpoint | Question | Used by |
|---|---|---|
| `GET /livez` | Is the process alive? Never touches dependencies | Kubernetes liveness probe |
| `GET /readyz` (alias `/health`) | Can it serve traffic? Checks the database; reports cache status; **503** if the database is down | Docker healthcheck, load balancer, Kubernetes readiness probe, uptime monitors |

Why two? A database outage should stop *routing* traffic to the API (readiness) but must not make an orchestrator *restart* healthy containers in a loop (liveness).
A down cache does not fail readiness: Redis is an optimisation.

## Alerts
Rules in `deploy/prometheus/alerts.yml`; view firing alerts at `http://localhost:9090/alerts`.

| Alert | Fires when | First thing to check |
|---|---|---|
| ApiInstanceDown | an API replica is unreachable 1 min | `docker compose ps`, `logs backend` |
| WorkerDown | worker unreachable 2 min | `logs worker`; clicks queue meanwhile |
| HighErrorRate | > 5% of requests are 5xx for 5 min | recent deploy? `logs backend` |
| SlowRedirects | redirect p95 > 250 ms for 10 min | cache hit rate, database load |
| ClickBacklogGrowing | queue > 5000 for 5 min | worker slow/stuck; add workers |
| ClicksDeadLettered | any event dead-lettered in 15 min | inspect `clicks:dead` ([RUNBOOK](RUNBOOK.md)) |
| LowCacheHitRate | hit ratio < 50% for 15 min | is Redis down or evicting? |

**Notifications:** Prometheus only *evaluates* alerts. To get an email/Slack/PagerDuty message add **Alertmanager**: a container plus an `alerting:` block in `prometheus.yml` and a receiver config. Not included to keep the stack small. Cheapest alternative today: a free external uptime monitor (UptimeRobot, Better Stack) on `https://DOMAIN/readyz`.

## Tracing
Full distributed tracing (OpenTelemetry → Jaeger/Tempo) is **not** included: with one API and one worker, the request id gives most of the value at a fraction of the complexity ([ADR 0014](adr/0014-observability-approach.md)). Add it when a request crosses several services: instrument FastAPI, SQLAlchemy and Redis with the OpenTelemetry auto-instrumentation packages and export to a collector.

## Dashboards
Grafana is provisioned with the Prometheus data source. Build a dashboard from the queries above (one row each for traffic, errors, latency, cache, queue) and export it as JSON into `deploy/grafana/` so it's versioned.
