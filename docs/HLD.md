# High-Level Design

## Architecture
```mermaid
flowchart LR
  user["Browser"] --> web["React frontend: Vite or local nginx"]
  web -->|"/api, /code, WebSocket"| api["FastAPI"]
  api -->|"cache-aside, rate limits"| redis[("Upstash Redis REST")]
  api --> db[("SQLite locally / Supabase PostgreSQL in production")]
  api -->|"XADD click event"| redis
  redis -->|"consumer group"| worker["Worker"]
  worker -->|"batch insert"| db
  api -->|"poll persisted clicks"| db
  prom["Optional local Prometheus"] -.scrape.-> api
  prom -.scrape.-> worker
```
**Style:** client-server, layered modular monolith, with one asynchronous event pipeline.
Local development uses SQLite. Production uses Supabase PostgreSQL; optional
caching and queued click processing use Upstash Redis REST over HTTPS.

## Components
| Component | Responsibility |
|---|---|
| React frontend | Vite dev server locally, or nginx in the optional Docker stack |
| API (FastAPI) | Auth, links, analytics reads, admin, redirects, WebSocket fan-out |
| Worker | Consumes click events and writes them idempotently |
| SQLite | Local source of truth: users, links, clicks, audit log |
| Upstash Redis REST | Optional redirect cache, rate-limit counters, click queue (Streams) |
| Prometheus/Grafana | Local metrics and dashboards (optional Compose overlay) |

## Key flows
**Redirect (hot path):** gateway → API → rate limit → cache lookup → (miss: database, then fill cache) → `307` →
*after* the response, publish a click event. Sequence in [LLD](LLD.md#redirect-and-click-pipeline).

**Click pipeline (event-driven):** redirect publishes an event; the worker stores it. The API writes clicks
directly to SQLite when Upstash is unavailable.

**Create link:** authenticated, rate-limited, URL validated → insert → Base62 code from the row id → audit entry → one commit.

**Live stats:** browser opens an authenticated WebSocket; the API polls SQLite for newly persisted clicks.

## Technology choices
React + FastAPI ([0001](adr/0001-stack.md)) · Base62 codes ([0002](adr/0002-base62-codes.md)) · JWT ([0003](adr/0003-jwt-in-localstorage.md)) ·
Upstash Redis REST cache ([0004](adr/0004-redis-cache-aside.md)) · event pipeline ([0005](adr/0005-click-event-pipeline.md)) ·
SQLite + migrations · rate limiting ([0007](adr/0007-rate-limiting.md)) ·
unit of work ([0008](adr/0008-unit-of-work.md)) · modular monolith ([0009](adr/0009-modular-monolith.md)) · REST ([0010](adr/0010-rest-over-graphql.md)) ·
RBAC ([0011](adr/0011-rbac-and-admin-cli.md)) · OAuth ([0012](adr/0012-github-oauth.md)) · gateway ([0013](adr/0013-gateway-and-same-origin.md)) ·
observability ([0014](adr/0014-observability-approach.md)).

## Known limitations
- JWT in `localStorage` (XSS trade-off), no refresh tokens or "log out everywhere".
- Fixed-window rate limiting allows a burst at window edges.
- Codes are sequential-looking (guessable); links are public by design.
- Upstash Streams are trimmed at 100k entries: a worker outage of many hours under heavy load could drop old events (alert on backlog).
- Click delivery is at-least-once and made idempotent; a crash between the redirect and the queue write can lose that single click.
- No link expiry, custom aliases, or malware scanning.
