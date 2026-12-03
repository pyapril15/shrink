# Local observability: logs, metrics, health, alerts

## Logs
- Readable text locally by default; set `LOG_JSON=true` for structured JSON lines. One line per HTTP request (method, path, status, duration) plus application events.
- Every line carries a **request id**: the gateway creates `X-Request-ID`, the API logs it and returns it, and the click event carries it to the worker. To trace one request: `docker compose logs backend worker | grep <request_id>`.
- Probe endpoints (`/livez`, `/readyz`, `/metrics`) are not logged, so logs stay useful.
- The Docker Compose logs are local to the development machine.

## Metrics (Prometheus)
Exposed at `/metrics` on the API and on the worker (`:9101`). The optional local Prometheus overlay scrapes both services.

| Metric | Meaning |
|---|---|
| `http_requests_total{method,route,status}` | traffic and errors. `route` is the **template** (`/{code}`), never the raw path, to keep cardinality low |
| `http_request_duration_seconds` (histogram) | latency percentiles |
| `redirects_total{result}` | `cache_hit`, `cache_miss`, `not_found`, `disabled` |
| `rate_limited_total{rule}` | 429s per rule (login, shorten, ...) |
| `click_events_total{path}` | `queued` (normal) vs `direct` (Upstash was unavailable) |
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
Which to watch first (the "golden signals"): **traffic** (requests/s), **errors** (5xx ratio), **latency** (redirect p95), **saturation** (queue backlog, SQLite write contention).

## Health checks
| Endpoint | Question | Used by |
|---|---|---|
| `GET /livez` | Is the process alive? Never touches dependencies | Local checks |
| `GET /readyz` (alias `/health`) | Can it serve requests? Checks the database; reports cache status; **503** if the database is down | Local Docker healthcheck |

Why two? A database outage should be visible in readiness but must not make an orchestrator restart a healthy API process in a loop.
A down cache does not fail readiness: Upstash is an optional optimization.

## Alerts
Rules in `observability/prometheus/alerts.yml`; view firing alerts at `http://localhost:9090/alerts`.

| Alert | Fires when | First thing to check |
|---|---|---|
| ApiInstanceDown | API is unreachable for 1 min | `docker compose ps`, `logs backend` |
| WorkerDown | worker unreachable 2 min | `logs worker`; clicks queue meanwhile |
| HighErrorRate | > 5% of requests are 5xx for 5 min | inspect `logs backend` |
| SlowRedirects | redirect p95 > 250 ms for 10 min | cache hit rate, database load |
| ClickBacklogGrowing | queue > 5000 for 5 min | worker slow/stuck; inspect worker logs |
| ClicksDeadLettered | any event dead-lettered in 15 min | inspect `clicks:dead` in the Upstash console |
| LowCacheHitRate | hit ratio < 50% for 15 min | is Upstash unavailable or evicting? |

**Notifications:** Prometheus only *evaluates* alerts. Notifications are not configured in this local setup.

## Tracing
Full distributed tracing (OpenTelemetry → Jaeger/Tempo) is **not** included: with one API and one worker, the request id gives most of the value at a fraction of the complexity ([ADR 0014](adr/0014-observability-approach.md)). Add it when a request crosses several services: instrument FastAPI, SQLAlchemy and Upstash Redis REST with the OpenTelemetry auto-instrumentation packages and export to a collector.

## Dashboards
Grafana is provisioned with the Prometheus data source. Build a dashboard from the queries above (one row each for traffic, errors, latency, cache, queue) and export it as JSON into `observability/grafana/` so it's versioned.
