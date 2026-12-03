# Architecture decisions

Each entry records the choice, the reason, and the main trade-off accepted.

---

## Stack: FastAPI + PostgreSQL + Redis + React (Vite)

Python with FastAPI because it is typed, async-capable, and generates OpenAPI docs automatically.
PostgreSQL for durability and ACID transactions. Redis for the cache, rate-limit counters, event
queue, and pub/sub — four features, one dependency. React + Vite for a standard SPA; nginx serves
it and acts as the gateway, so the frontend and API share one origin in every environment.

## Short codes: base-62 encoding of the row ID

`encode_base62(id + 1_000_000)` turns every new row into a unique 4–6 character code. No random
generation, no collision check, no retry loop. The offset avoids 1-character codes.

**Trade-off:** codes are sequential, so a user can guess adjacent codes exist. For this project
short links are public by design, so that is acceptable.

## Redis cache-aside for redirects

On a redirect: check Redis first, fall back to PostgreSQL on a miss, then write the result back
to Redis. The API works without Redis (every Redis call is wrapped in try/except and returns a
cache-miss on failure). Negative caching (60 s TTL) prevents hammering for non-existent codes.

## Click event pipeline: Redis Streams + worker

The redirect route fires a background task that publishes to a Redis Stream. A separate worker
process consumes it in batches and writes to PostgreSQL. This decouples redirect latency from
database write latency, and lets the queue absorb traffic spikes without overloading Postgres.

**At-least-once delivery** is handled by consumer groups + XACK. Inserts are idempotent via a
unique `event_id` column, so processing an event twice stores it once.

**Dead-letter:** after `WORKER_MAX_DELIVERIES` failed attempts an event moves to `clicks:dead`
so one bad message can't stall the queue.

**Redis down:** `record_click` falls back to writing directly to the database.

## JWT in localStorage

Simpler than cookies for a single-page app: no CSRF protection needed. The trade-off is XSS
exposure, which is mitigated by a strict Content-Security-Policy set in nginx. After GitHub OAuth
the token is returned in the URL fragment (`#token=...`) so it never appears in server logs.

## Unit of Work: services flush, routers commit

Services call `db.flush()` to stage changes without committing. The router always owns the final
`db.commit()`. This guarantees that an action and its audit log entry always succeed or fail in
the same transaction — no audit entry without the action, and no action without an audit entry.

## Rate limiting: fixed-window counters in Redis

Simple to reason about and cheap to implement. Falls back to in-process counters if Redis is
unavailable so limits never fail open. Per-IP for public routes, per-user for authenticated ones.

## RBAC: role column + CLI promotion

Roles (`user` / `admin`) are stored on the `users` table and re-read from the database on every
request. Admin privileges can only be granted via the CLI, never through the HTTP API, so a
vulnerability in the web layer cannot escalate privileges. Demotion takes effect immediately.

## REST over other protocols

Standard HTTP verbs and status codes. No GraphQL (overkill for this surface area), no gRPC
(browser support requires a proxy). WebSocket is used only for the real-time click feed.

## Modular monolith

One Python package with clearly separated layers (`api/`, `services/`, `infra/`, `db/`, `core/`,
`worker/`). Each layer depends only on the layers below it. Easy to follow in a code review and
straightforward to split into services later if needed.

## Observability: structured logs + Prometheus + health probes

Structured JSON logs with a `request_id` context variable (set in the HTTP middleware, carried
through background tasks and into the worker). Prometheus counters and histograms scraped from
`/metrics` (blocked from the public by nginx). Two health endpoints: `/livez` (never touches
dependencies) and `/readyz` (checks the DB; Redis down is not a failure).
