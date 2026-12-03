# Shrink — Local URL Shortener

Local URL shortener built with React, FastAPI, SQLite, and optional Upstash Redis REST.

Features: JWT auth, GitHub OAuth, RBAC, analytics, live WebSocket updates, rate limiting, and an optional Gemini assistant.

## Screenshots

| Sign in | Link workspace |
|---|---|
| ![Shrink sign-in page](frontend/public/site_image/login.png) | ![Shrink link workspace](frontend/public/site_image/empty_home_page.png) |

```mermaid
flowchart LR
  Browser --> frontend[React frontend]
  frontend -->|API and WebSocket| api[FastAPI]
  api --> db[(SQLite locally / PostgreSQL in production)]
  api --> upstash[(Upstash Redis REST)]
  upstash -.stream.-> worker[Worker]
  worker --> db
  api -.polls persisted clicks.-> db
```

## Features

| Feature | Implementation |
|---|---|
| **Shortening** | Base-62 encoding of row IDs — no collisions |
| **Fast redirects** | Upstash Redis REST cache-aside, work done after response |
| **Auth** | Argon2 passwords, short-lived JWTs, GitHub OAuth 2.0 |
| **Analytics** | Click events queued in Upstash Redis Stream, consumed by worker |
| **Real-time** | WebSocket polls persisted SQLite clicks |
| **RBAC** | Roles stored in DB; admin promotion CLI-only |
| **Security** | Rate limits, URL validation (SSRF prevention), audit log, non-root containers |
| **Observability** | Structured JSON logs, Prometheus metrics, health probes |
| **Reliability** | Works without Upstash; at-least-once event delivery with idempotent inserts |
| **Gemini assistant** | Optional link and analytics suggestions; actions require your confirmation |

## Project structure

```
├── backend/            Python 3.12+ (FastAPI, SQLAlchemy, httpx)
│   ├── app/
│   │   ├── api/        HTTP handlers, schemas, auth/rate-limit dependencies
│   │   ├── services/   Business logic (links, users, analytics)
│   │   ├── infra/      Upstash REST: cache, rate limits, event stream
│   │   ├── core/       Config, security, logging, metrics
│   │   ├── db/         SQLAlchemy models, session factory
│   │   ├── worker/     Click event consumer
│   │   └── cli.py      Admin role promotion/demotion
│   ├── migrations/     Alembic (2 migrations)
│   └── tests/          pytest suite (pytest + TestClient)
├── frontend/           React + Vite
├── observability/      Local Prometheus and Grafana configuration
├── docs/               Local setup, HLD, LLD, database, API, security
└── postman/            75 requests, 3 environments, WebSocket check script
```

## Quick start (Docker)

```powershell
Copy-Item .env.example .env
# Set GEMINI_API_KEY in .env to enable the optional assistant.
docker compose up --build
```

`APP_ENV=development` uses SQLite at `http://localhost:8080`; API docs are at
`http://localhost:8080/docs`. To run the Docker stack against Supabase, set
`APP_ENV=production` in `.env` and replace the production database, secret, and
public URL placeholders first. Rebuild/restart with the same Compose command;
the API, migration job, worker, and frontend share the selected configuration.
SQLite persists in the `sqlite-data` volume. Upstash is optional; configure its
REST URL and token to enable caching and queued click processing.

Public Docker Hub images are available for the [backend](https://hub.docker.com/r/ypapril15/shrink-backend)
and [frontend](https://hub.docker.com/r/ypapril15/shrink-frontend). These images
can be pulled by anyone, but Docker Hub does not host a running website or
provide a public site URL; see [Docker Hub images](docs/DOCKER_HUB.md).

Docker Compose supports both development and production configuration through
`APP_ENV`. For the public Railway/Supabase deployment, follow
[Railway deployment](docs/RAILWAY_DEPLOYMENT.md).

## Local development

Runs the backend and frontend outside Docker for fast iteration:

```powershell
# Copy .env.example to .env and configure SECRET_KEY.
# Rotate the Upstash token previously pasted in chat before adding the new
# UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN values to .env.

# Terminal 1: Backend
Set-Location backend
Copy-Item .env.example .env
# SQLite is the default; data is stored in backend/shrink.db
uv sync
uv run --env-file .env alembic upgrade head
uv run --env-file .env uvicorn app.main:app --reload

# Terminal 2: Worker
# Only needed when both Upstash REST variables are configured.
Set-Location backend
uv run --env-file .env python -m app.worker

# Terminal 3: Frontend
Set-Location frontend
npm ci
npm run dev
```

Open http://localhost:5173. Backend at http://localhost:8000/docs.

## Documentation

All documentation lives in [`docs/`](docs/).

| Document | Contents |
|---|---|
| [HLD](docs/HLD.md) | Local architecture and components |
| [LLD](docs/LLD.md) | Modules, classes, sequence diagrams |
| [DATABASE](docs/DATABASE.md) | Schema, indexes, migrations |
| [API](docs/API.md) | REST endpoints, WebSocket protocol |
| [SECURITY](docs/SECURITY.md) | Auth, RBAC, threat model |
| [OBSERVABILITY](docs/OBSERVABILITY.md) | Logs, metrics, health checks |
| [LOCAL_SETUP](docs/LOCAL_SETUP.md) | Local SQLite and Docker setup |
| [RAILWAY_DEPLOYMENT](docs/RAILWAY_DEPLOYMENT.md) | Production Railway services with Supabase PostgreSQL and Upstash |

## Tests

```bash
cd backend
uv run pytest -v
```

The suite covers auth, links, analytics, assistant safety, admin, OAuth, observability, real-time, and unit functions.

## Admin commands

```bash
cd backend
uv run python -m app.cli promote <username>
uv run python -m app.cli demote <username>
```

## Stack

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.x, Alembic, httpx, Prometheus client
- **Frontend:** React 18, Vite
- **Data:** local SQLite, optional Upstash Redis REST
- **Local tooling:** Docker Compose, Prometheus, Grafana

## License

MIT
