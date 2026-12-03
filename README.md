# Shrink — URL Shortener

Production-ready URL shortener demonstrating scalable system design. React + FastAPI + PostgreSQL + Redis.
Includes authentication (JWT and GitHub OAuth), RBAC, click analytics, real-time WebSockets, event-driven
architecture, rate limiting, observability, CI/CD, and deployment automation.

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

All documentation lives in the [`docs/`](docs/) folder. See [docs/README.md](docs/README.md) for a complete index.

**Quick links:**

| Document | Purpose |
|---|---|
| [Quick Start Guide](docs/README.md) | Complete documentation index organized by role |
| [Free Hosting Options](docs/FREE_HOSTING.md) | Compare Oracle, GCP, AWS, and other free VPS options |
| [Oracle Deployment](docs/ORACLE_SETUP.md) | Detailed Oracle Cloud Free Tier walkthrough |
| [CI/CD Setup](docs/CI_CD.md) | Automated GitHub Actions → VPS deployment |
| [API Reference](docs/API.md) | REST endpoints, WebSocket protocol |
| [Architecture](docs/HLD.md) · [Design](docs/LLD.md) | System design and implementation |
| [Operations](docs/RUNBOOK.md) | Backup, restore, troubleshooting |

**For new developers:** Start with [docs/README.md](docs/README.md) → [docs/HLD.md](docs/HLD.md) → code.

**For deployment:** [docs/FREE_HOSTING.md](docs/FREE_HOSTING.md) → choose platform → [docs/CI_CD.md](docs/CI_CD.md)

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

GitHub Actions builds multi-arch Docker images (amd64 + arm64) on every push to main. Deploy to any
Linux VPS — Oracle Cloud, Google Cloud, AWS, Hetzner, or any Ubuntu server. See [FREE_HOSTING](docs/FREE_HOSTING.md)
for a comparison of free options and [CI_CD](docs/CI_CD.md) for automated deployment setup.

## Stack

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.x, Alembic, Redis, Prometheus client
- **Frontend:** React 18, Vite
- **Data:** PostgreSQL 16, Redis 7
- **Ops:** Docker, Caddy (auto TLS), nginx, Prometheus, Grafana
- **CI/CD:** GitHub Actions (tests, migrations check, frontend build, publish images, deploy)

## License

MIT
