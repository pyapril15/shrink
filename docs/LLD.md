# Low-Level Design

## Backend layers
```
app/
  main.py            app wiring, middleware, health/metrics, the public redirect route
  api/               HTTP layer: parse input, check who is calling, call services, shape output
    routers/         auth, oauth, links, admin, realtime (WebSocket)
    deps.py          get_current_user (authentication), require_role (authorization)
    limits.py        rate-limit dependencies
    schemas.py       request/response models = the API contract
  services/          business logic. Plain functions, no HTTP knowledge, never commit
    links.py users.py audit.py analytics.py shortcode.py validators.py useragent.py
  infra/             talks to Upstash REST: cache.py, ratelimit.py, events.py
  db/                session.py (engines, sessions), models.py (tables)
  core/              config, security (hashing, JWT), logging, metrics, redis_client
  worker/            the click consumer process
  cli.py             admin command line (promote/demote)
```
**Dependency rule:** arrows only point downward: `api → services → db`, `services → infra → core`.
`services` never import FastAPI; `db` imports nothing from the layers above. This keeps services testable without HTTP.

## Class diagram (data model and main collaborators)
```mermaid
classDiagram
  class User {
    +int id
    +str username
    +str password_hash
    +str role
    +str github_id
  }
  class Url {
    +int id
    +str short_code
    +str original_url
    +int click_count
    +bool is_active
  }
  class Click {
    +int id
    +datetime clicked_at
    +str referrer
    +str device
    +str browser
    +str event_id
  }
  class AuditLog {
    +int id
    +str action
    +str target
    +str ip
  }
  User "1" --> "*" Url : owns
  Url "1" --> "*" Click : receives
  User "1" --> "*" AuditLog : performs
  class links_service { +create_short_url() +delete_link() +set_active() }
  class analytics_service { +record_click() +insert_click_batch() +get_analytics() }
  class cache { +lookup() +store() +forget() }
  class events { +publish_click() }
  links_service ..> Url
  analytics_service ..> Click
  analytics_service ..> events
```

## API contract
Protected routes need `Authorization: Bearer <jwt>`. Full details and error shapes: [API](API.md).

| Method & path | Auth | Rate limit | Success | Errors |
|---|---|---|---|---|
| `POST /api/v1/auth/register` | none | 10/h/IP | 201 token | 409, 422, 429 |
| `POST /api/v1/auth/login` | none | 10/5min/IP | 200 token | 401, 422, 429 |
| `GET /api/v1/auth/me` | user | | 200 `{id, username, role}` | 401 |
| `GET /api/v1/auth/providers` | none | | 200 `{github}` | |
| `GET /api/v1/auth/github/login` · `/callback` | none | 10/5min/IP | 302 | 404 if not configured |
| `POST /api/v1/shorten` | user | 30/min/user | 201 link | 401, 422, 429 |
| `GET /api/v1/links?limit&offset` | user | | 200 list | 401, 422 |
| `GET /api/v1/stats/{code}` | owner | | 200 link | 401, 404 |
| `GET /api/v1/stats/{code}/analytics?days` | owner | | 200 analytics | 401, 404, 422 |
| `DELETE /api/v1/links/{code}` | owner | | 204 | 401, 404 |
| `GET /api/v1/admin/users` · `/audit-logs` | admin | | 200 list | 401, 403 |
| `POST /api/v1/admin/links/{code}/disable` · `/enable` | admin | | 200 link | 401, 403, 404 |
| `WS /api/v1/ws/links/{code}` | owner | | stream of clicks | close 4401 / 4404 |
| `GET /{code}` | none | 300/min/IP | 307 | 404, 410, 429 |
| `GET /livez` · `/readyz` · `/metrics` | none (metrics blocked at gateway) | | 200 | 503 (readyz) |

## Redirect and click pipeline
```mermaid
sequenceDiagram
  participant V as Visitor
  participant A as API
  participant R as Upstash REST
  participant D as SQLite
  participant W as Worker
  V->>A: GET /4c92
  A->>R: GET url:4c92
  alt cache hit
    R-->>A: {id, url}
  else miss
    A->>D: SELECT by short_code
    D-->>A: link
    A->>R: SET url:4c92 (TTL 1h)
  end
  A-->>V: 307 Location: original URL
  Note over A: response already sent
  A->>R: XADD clicks:stream (event_id, url_id, referrer, user agent, request id)
  W->>R: XREADGROUP (poll)
  R-->>W: batch of events
  W->>D: insert new clicks, click_count += n (one transaction)
  W->>R: XACK
  A->>D: poll for persisted clicks
  A-->>V: WebSocket {"type":"click"}
```
**If Upstash is unavailable:** the API skips the `XADD` and inserts the click directly (same function, same idempotency rules).
**If the worker crashes mid-batch:** unacknowledged events are re-claimed after 60 s by any worker; after 5 failed attempts an event moves to `clicks:dead`.

## Login (password)
```mermaid
sequenceDiagram
  participant S as SPA
  participant A as API
  participant D as SQLite
  S->>A: POST /auth/login {username, password}
  A->>A: rate limit per IP
  A->>D: find user
  A->>A: verify Argon2 hash (dummy hash if unknown user)
  A->>D: audit entry (login or login_failed), commit
  A-->>S: 200 {access_token}
  S->>A: GET /links with Bearer token
  A->>A: verify signature and expiry
  A->>D: load user (role read fresh each request)
  A-->>S: 200
```

## Login with GitHub (OAuth 2.0 authorization code)
```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant G as GitHub
  B->>A: GET /auth/github/login
  A-->>B: 302 to GitHub + state, state also in httpOnly cookie
  B->>G: user approves
  G-->>B: 302 to /auth/github/callback?code&state
  B->>A: callback (with cookie)
  A->>A: state equals cookie?
  A->>G: POST code + client secret (server to server)
  G-->>A: access token
  A->>G: GET /user
  G-->>A: id, login
  A->>A: find or create user, audit, commit
  A-->>B: 302 to SPA /#token=JWT
```

## WebSocket live feed
See [API: WebSocket protocol](API.md#websocket-protocol). Flow: accept → first message `{token}` within 5 s → verify owner → poll SQLite for new click rows → forward messages → clean up on disconnect.

## Error handling
| Situation | Behaviour |
|---|---|
| Validation error | 422 with field details (Pydantic) |
| Not logged in / bad token | 401 + `WWW-Authenticate`; SPA clears the token |
| Wrong role | 403 |
| Someone else's link | 404 (not 403), so existence isn't revealed |
| Rate limited | 429 + `Retry-After` |
| Unhandled exception | logged with stack trace; client gets `{"detail":"Internal server error","request_id":...}` |

## Failure behaviour
| Failure | Behaviour |
|---|---|
| Upstash unavailable | Cache = miss, limits counted in-process, clicks written directly. Retried after 10 s (circuit breaker) |
| Worker down | Events wait in the stream (up to 100k); alert `WorkerDown` / `ClickBacklogGrowing` |
| Database down | `/readyz` 503, cached redirects keep working, `/livez` stays 200 |
| Stale cache after delete/disable | Prevented by `cache.forget` in the same request |
| Duplicate event delivery | Skipped via unique `event_id` |
| Click for a deleted link | Skipped by the worker |

## Configuration
Environment variables only, read in `core/config.py`: `APP_ENV`, `SQLITE_DATABASE_URL`, `SUPABASE_DATABASE_URL` / `DATABASE_URL`, `READ_DATABASE_URL`, `PRODUCTION_SECRET_KEY`, `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN`,
`SECRET_KEY`, `BASE_URL`, `FRONTEND_ORIGIN`, `GITHUB_CLIENT_ID/SECRET`, `RATE_LIMIT_ENABLED`, `TRUST_PROXY_HEADERS`, `LOG_LEVEL`, `LOG_JSON`.
`APP_ENV=development` selects SQLite; `APP_ENV=production` selects PostgreSQL
and refuses to start without a strong `PRODUCTION_SECRET_KEY`.
