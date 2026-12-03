# Documentation

Complete documentation for the Shrink URL shortener.

## Getting Started

| Document | Contents |
|---|---|
| [../README.md](../README.md) | Project overview, quick start |
| [../GCP_SETUP.md](../GCP_SETUP.md) | Complete Google Cloud deployment guide (start here) |
| [REQUIREMENTS](REQUIREMENTS.md) | Functional and non-functional requirements |

## Architecture & Design

| Document | Contents |
|---|---|
| [HLD](HLD.md) | High-level design: components, flows, scaling |
| [LLD](LLD.md) | Low-level design: modules, classes, sequences |
| [DATABASE](DATABASE.md) | Schema, indexes, constraints, migrations |

## API & Integration

| Document | Contents |
|---|---|
| [API](API.md) | REST endpoints, request/response schemas, WebSocket protocol |

## Security & Operations

| Document | Contents |
|---|---|
| [SECURITY](SECURITY.md) | Authentication, authorization, threat model, audit log |
| [OBSERVABILITY](OBSERVABILITY.md) | Logging, metrics, health checks, alerts |
| [RUNBOOK](RUNBOOK.md) | Backup, restore, troubleshooting playbooks |

## Deployment

| Document | Contents |
|---|---|
| [DEPLOYMENT](DEPLOYMENT.md) | Docker Compose, Kubernetes, general deployment |
| [CI_CD](CI_CD.md) | GitHub Actions pipeline, automated deployment |
| [../GCP_SETUP.md](../GCP_SETUP.md) | Google Cloud e2-micro setup (complete step-by-step) |

## Quick Links by Task

| Task | Document |
|---|---|
| **Deploy to Google Cloud** | [../GCP_SETUP.md](../GCP_SETUP.md) |
| **Set up CI/CD** | [CI_CD.md](CI_CD.md) |
| **Understand architecture** | [HLD.md](HLD.md) → [LLD.md](LLD.md) |
| **Use the API** | [API.md](API.md) |
| **Troubleshoot issues** | [RUNBOOK.md](RUNBOOK.md) |
| **Configure monitoring** | [OBSERVABILITY.md](OBSERVABILITY.md) |
| **Review security** | [SECURITY.md](SECURITY.md) |

## Document Purpose

**For learning the system:**
1. [../README.md](../README.md) — project overview
2. [REQUIREMENTS](REQUIREMENTS.md) — what it does
3. [HLD](HLD.md) — how it works
4. [LLD](LLD.md) — implementation details

**For deploying:**
1. [../GCP_SETUP.md](../GCP_SETUP.md) — Google Cloud deployment
2. [CI_CD](CI_CD.md) — automate deployments
3. [RUNBOOK](RUNBOOK.md) — operations

**For integrating:**
1. [API](API.md) — endpoints and schemas
2. [../postman/](../postman/) — ready-to-use requests

**For database work:**
1. [DATABASE](DATABASE.md) — schema, indexes, migrations
2. [../backend/migrations/](../backend/migrations/) — Alembic scripts

## Contributing

When adding features:
- Update [REQUIREMENTS](REQUIREMENTS.md) if scope changes
- Update [API](API.md) for new/changed endpoints
- Update [HLD](HLD.md) or [LLD](LLD.md) if architecture changes
- Add Postman requests for new endpoints

Keep docs concise. Explain **why**, not **what** (code shows what).
