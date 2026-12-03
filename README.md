# Shrink — Local URL Shortener

Local URL shortener built with React, FastAPI, SQLite, and Redis.

Features: JWT auth, GitHub OAuth, RBAC, analytics, live WebSocket updates, rate limiting, and an optional Gemini assistant.

```mermaid
flowchart LR
  Browser --> frontend[React frontend]
  frontend -->|API and WebSocket| api[FastAPI]
  api --> db[(SQLite database file)]
  api --> redis[(Redis)]
  redis -.stream.-> worker[Worker]
  worker --> db
  worker -.pub/sub.-> api
```

## Features

| Feature | Implementation |
|---|---|
| **Shortening** | Base-62 encoding of row IDs — no collisions |
| **Fast redirects** | Redis cache-aside, work done after response |
| **Auth** | Argon2 passwords, short-lived JWTs, GitHub OAuth 2.0 |
| **Analytics** | Click events queued in Redis Stream, consumed by worker |
| **Real-time** | WebSocket delivers live clicks via Redis Pub/Sub |
| **RBAC** | Roles stored in DB; admin promotion CLI-only |
| **Security** | Rate limits, URL validation (SSRF prevention), audit log, non-root containers |
| **Observability** | Structured JSON logs, Prometheus metrics, health probes |
| **Reliability** | Works without Redis; at-least-once event delivery with idempotent inserts |
| **Gemini assistant** | Optional link and analytics suggestions; actions require your confirmation |

## Project structure

```
├── backend/            Python 3.12+ (FastAPI, SQLAlchemy, Redis)
│   ├── app/
│   │   ├── api/        HTTP handlers, schemas, auth/rate-limit dependencies
│   │   ├── services/   Business logic (links, users, analytics)
│   │   ├── infra/      Redis: cache, rate limits, event stream
│   │   ├── core/       Config, security, logging, metrics
│   │   ├── db/         SQLAlchemy models, session factory
│   │   ├── worker/     Click event consumer
│   │   └── cli.py      Admin role promotion/demotion
│   ├── migrations/     Alembic (2 migrations)
│   └── tests/          62 tests (pytest + TestClient)
├── frontend/           React + Vite
├── observability/      Local Prometheus and Grafana configuration
├── docs/               Local setup, HLD, LLD, database, API, security
└── postman/            75 requests, 3 environments, WebSocket check script
```

## Quick start (Docker)

```powershell
Copy-Item .env.example .env     # Set SECRET_KEY
# Set GEMINI_API_KEY in .env to enable the optional assistant.
docker compose up --build
```

Open http://localhost:8080. API docs are at http://localhost:8080/docs. The
SQLite database and Redis run locally in Docker; SQLite data persists in the
`sqlite-data` Docker volume.

Public Docker Hub images are available for the [backend](https://hub.docker.com/r/ypapril15/shrink-backend)
and [frontend](https://hub.docker.com/r/ypapril15/shrink-frontend). These images
can be pulled by anyone, but Docker Hub does not host a running website or
provide a public site URL; see [Docker Hub images](docs/DOCKER_HUB.md).

This Compose setup is for local use; it does not create a public website URL.
Publishing a Docker image to a registry such as Docker Hub only shares the
image. Public access requires running the app on an internet-accessible host
and configuring a domain, HTTPS, and production secrets. Deployment and CI/CD
are intentionally not included in this local project.

## Local development

Runs the backend and frontend outside Docker for fast iteration:

```powershell
# Set up root .env first (copy .env.example and set SECRET_KEY).

# Terminal 1: local Redis
docker compose up -d redis

# Terminal 2: Backend
Set-Location backend
Copy-Item .env.example .env
# SQLite is the default; data is stored in backend/shrink.db
uv sync
uv run --env-file .env alembic upgrade head
uv run --env-file .env uvicorn app.main:app --reload

# Terminal 3: Worker
Set-Location backend
uv run --env-file .env python -m app.worker

# Terminal 4: Frontend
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

## Tests

```bash
cd backend
uv run pytest -v
```

Coverage: 62 tests covering auth, links, analytics, assistant safety, admin, OAuth, observability, real-time, unit functions.

## Admin commands

```bash
cd backend
uv run python -m app.cli promote <username>
uv run python -m app.cli demote <username>
```

## Stack

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.x, Alembic, Redis, Prometheus client
- **Frontend:** React 18, Vite
- **Data:** local SQLite, local Redis 7
- **Local tooling:** Docker Compose, Prometheus, Grafana

## License

MIT
