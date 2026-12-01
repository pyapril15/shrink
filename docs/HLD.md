# High-Level Design

## Architecture
```mermaid
flowchart LR
  user["Browser"] -->|HTTPS| caddy["Caddy: TLS"]
  caddy --> web["web: nginx gateway + React files"]
  web -->|"/api, /code, WebSocket"| api["FastAPI replicas"]
  api -->|"cache-aside, rate limits"| redis[("Redis")]
  api --> pg[("PostgreSQL primary")]
  api -.->|"analytics reads"| replica[("Read replica: optional")]
  api -->|"XADD click event"| redis
  redis -->|"consumer group"| worker["Worker"]
  worker -->|"batch insert"| pg
  worker -->|"PUBLISH live:id"| redis
  redis -->|"SUBSCRIBE"| api
  prom["Prometheus"] -.scrape.-> api
  prom -.scrape.-> worker
```
**Style:** client-server, layered modular monolith, with one asynchronous event pipeline.
The API is stateless; all state lives in PostgreSQL and Redis, so API containers can be added or killed freely.

## Components
| Component | Responsibility |
|---|---|
| Caddy | HTTPS certificates, public entry point (production only) |
| web (nginx) | Serves the SPA, routes `/api`, short codes and WebSockets to the API, load balances replicas, security headers |
| API (FastAPI) | Auth, links, analytics reads, admin, redirects, WebSocket fan-out |
| Worker | Consumes click events, writes them idempotently, publishes live updates |
| PostgreSQL | Source of truth: users, links, clicks, audit log |
| Redis | Redirect cache, rate-limit counters, click queue (Streams), live updates (Pub/Sub) |
| Prometheus/Grafana | Metrics, alerts (optional overlay) |

## Key flows
**Redirect (hot path):** gateway → API → rate limit → cache lookup → (miss: database, then fill cache) → `307` →
*after* the response, publish a click event. Sequence in [LLD](LLD.md#redirect-and-click-pipeline).

**Click pipeline (event-driven):** redirect publishes an event; the worker stores it and notifies open browsers.
If Redis is down the API writes the click directly, so analytics degrade but never break redirects.

**Create link:** authenticated, rate-limited, URL validated → insert → Base62 code from the row id → audit entry → one commit.

**Live stats:** browser opens a WebSocket, authenticates with its first message, and receives click events pushed from Redis Pub/Sub.

## Technology choices
React + FastAPI ([0001](adr/0001-stack.md)) · Base62 codes ([0002](adr/0002-base62-codes.md)) · JWT ([0003](adr/0003-jwt-in-localstorage.md)) ·
Redis cache ([0004](adr/0004-redis-cache-aside.md)) · event pipeline ([0005](adr/0005-click-event-pipeline.md)) ·
PostgreSQL + migrations ([0006](adr/0006-postgres-and-migrations.md)) · rate limiting ([0007](adr/0007-rate-limiting.md)) ·
unit of work ([0008](adr/0008-unit-of-work.md)) · modular monolith ([0009](adr/0009-modular-monolith.md)) · REST ([0010](adr/0010-rest-over-graphql.md)) ·
RBAC ([0011](adr/0011-rbac-and-admin-cli.md)) · OAuth ([0012](adr/0012-github-oauth.md)) · gateway ([0013](adr/0013-gateway-and-same-origin.md)) ·
observability ([0014](adr/0014-observability-approach.md)).

## How this scales
Ordered by effort. Do the cheap steps first, measure before doing the expensive ones.
1. **Cache hit rate.** Already the main lever; watch `redirects_total{result}`.
2. **More API replicas** (vertical first: a bigger server; then horizontal). `replicas: N` in Compose, an HPA in Kubernetes. Works because the API is stateless.
3. **More workers.** The consumer group splits events between them automatically.
4. **Read replica** for analytics (`READ_DATABASE_URL`): heavy reads leave the primary alone.
5. **Clicks table growth:** partition by month, drop old partitions, pre-aggregate daily totals.
6. **Queue upgrade:** Redis Streams → Kafka if you need replay over weeks, many independent consumers, or throughput beyond one Redis.
7. **CDN** in front for the static files; short-link redirects can even be cached at the edge for a few seconds.
8. **Sharding** by `short_code` only if one PostgreSQL primary truly becomes the bottleneck. See [DATABASE](DATABASE.md#sharding-and-partitioning).
9. **Split services** (redirect service vs management API) when teams or load profiles diverge, see [ADR 0009](adr/0009-modular-monolith.md).

## Known limitations
- JWT in `localStorage` (XSS trade-off), no refresh tokens or "log out everywhere".
- Fixed-window rate limiting allows a burst at window edges.
- Codes are sequential-looking (guessable); links are public by design.
- Redis Streams is trimmed at 100k entries: a worker outage of many hours under heavy load could drop old events (alert on backlog).
- Click delivery is at-least-once and made idempotent; a crash between the redirect and the queue write can lose that single click.
- No link expiry, custom aliases, malware scanning, or multi-region failover.
