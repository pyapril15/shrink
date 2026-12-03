# Shrink — URL Shortener

Production-ready URL shortener with React + FastAPI + PostgreSQL + Redis. Deployed on Google Cloud.

**Live Demo:** [Your GCP URL here]

Features: JWT auth, GitHub OAuth, RBAC, analytics, real-time WebSocket, rate limiting, full observability.

```mermaid
flowchart LR
  Browser -->|HTTPS| Caddy
  Caddy --> nginx[nginx + React]
  nginx -->|/api, /{code}, WebSocket| api[FastAPI x2]
  api --> pg[(PostgreSQL)]
  api --> redis[(Redis)]
  redis -.stream.-> worker[Worker]
  worker --> pg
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
| **Scaling** | Stateless API replicas behind nginx gateway |
| **Reliability** | Works without Redis; at-least-once event delivery with idempotent inserts |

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
│   └── tests/          57 tests (pytest + TestClient)
├── frontend/           React + Vite, served by nginx
├── deploy/             Caddy, Prometheus, Grafana, Kubernetes manifests
├── ops/                Deployment scripts, backup, restore
├── docs/               Requirements, HLD, LLD, ER, database, API, security, observability, runbook
└── postman/            75 requests, 3 environments, WebSocket check script
```

## Quick start (Docker)

```bash
cp .env.example .env     # Set POSTGRES_PASSWORD and SECRET_KEY
docker compose up --build
```

Open http://localhost:8080. API docs at http://localhost:8080/docs.

## Local development

Runs the backend and frontend outside Docker for fast iteration:

```bash
# Terminal 1: PostgreSQL + Redis
docker compose up -d db redis

# Terminal 2: Backend
cd backend
cp .env.example .env
# Edit backend/.env: set DATABASE_URL password
uv sync
uv run --env-file .env alembic upgrade head
uv run --env-file .env uvicorn app.main:app --reload

# Terminal 3: Worker
cd backend
uv run --env-file .env python -m app.worker

# Terminal 4: Frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Backend at http://localhost:8000/docs.

## Documentation

All documentation lives in [`docs/`](docs/).

| Document | Contents |
|---|---|
| [HLD](docs/HLD.md) | Architecture, components, scaling |
| [LLD](docs/LLD.md) | Modules, classes, sequence diagrams |
| [DATABASE](docs/DATABASE.md) | Schema, indexes, migrations |
| [API](docs/API.md) | REST endpoints, WebSocket protocol |
| [SECURITY](docs/SECURITY.md) | Auth, RBAC, threat model |
| [OBSERVABILITY](docs/OBSERVABILITY.md) | Logs, metrics, health checks |
| [DEPLOYMENT](docs/DEPLOYMENT.md) | CI/CD, Docker Compose, Kubernetes |
| [RUNBOOK](docs/RUNBOOK.md) | Backup, restore, incident response |
| [CI_CD](docs/CI_CD.md) | GitHub Actions pipeline setup |

**Deploying to Google Cloud?** See [GCP_SETUP.md](GCP_SETUP.md) for the complete step-by-step guide.

## Tests

```bash
cd backend
uv run pytest -v
```

Coverage: 57 tests covering auth, links, analytics, admin, OAuth, observability, real-time, unit functions.

## Admin commands

```bash
cd backend
uv run python -m app.cli promote <username>
uv run python -m app.cli demote <username>
```

## Production deployment

GitHub Actions builds multi-arch Docker images on every push to main and deploys to Google Cloud automatically.
See [GCP_SETUP.md](GCP_SETUP.md) for initial setup and [docs/CI_CD.md](docs/CI_CD.md) for CI/CD configuration.

## Stack

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.x, Alembic, Redis, Prometheus client
- **Frontend:** React 18, Vite
- **Data:** PostgreSQL 16, Redis 7
- **Ops:** Docker, Caddy (auto TLS), nginx, Prometheus, Grafana
- **CI/CD:** GitHub Actions (tests, migrations check, frontend build, publish images, deploy)

## License

MIT
