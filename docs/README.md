# Documentation Index

All project documentation organized by purpose. Start here to find what you need.

## 🚀 Getting Started

| Document | For | Contents |
|---|---|---|
| [REQUIREMENTS](REQUIREMENTS.md) | Product managers, stakeholders | What the system must do, constraints, out of scope |
| [../README.md](../README.md) | New developers | Quick start, tech stack, project structure |
| [FREE_HOSTING](FREE_HOSTING.md) | First deployment | Compare free hosting options (Oracle, GCP, AWS, etc.) |
| [ORACLE_SETUP](ORACLE_SETUP.md) | Oracle Cloud users | Detailed Oracle Cloud Free Tier walkthrough |

## 🏗️ Architecture & Design

| Document | For | Contents |
|---|---|---|
| [HLD](HLD.md) | Architects, senior engineers | High-level design: components, flows, scaling strategy |
| [LLD](LLD.md) | Engineers implementing features | Low-level design: modules, classes, sequences |
| [ER](ER.md) | Database engineers | Entity-relationship diagram, relationships |
| [DATABASE](DATABASE.md) | DBAs, backend engineers | Schema, indexes, constraints, sharding, migrations |
| [DECISIONS](DECISIONS.md) | Anyone wondering "why" | Architectural decisions and rationales |

## 🔌 API & Integration

| Document | For | Contents |
|---|---|---|
| [API](API.md) | Frontend devs, integrators | REST endpoints, WebSocket protocol, examples |
| [../postman/](../postman/) | QA, manual testers | 75 Postman requests, 3 environments |

## 🔒 Security & Operations

| Document | For | Contents |
|---|---|---|
| [SECURITY](SECURITY.md) | Security engineers, auditors | Threat model, auth, RBAC, SSRF prevention, audit log |
| [OBSERVABILITY](OBSERVABILITY.md) | SREs, oncall engineers | Logs, metrics, health checks, alerts |
| [RUNBOOK](RUNBOOK.md) | Oncall, incident responders | Backup, restore, troubleshooting playbooks |

## 📦 Deployment & CI/CD

| Document | For | Contents |
|---|---|---|
| [DEPLOYMENT](DEPLOYMENT.md) | DevOps, platform engineers | General deployment guide: VPS, Kubernetes, Docker |
| [FREE_HOSTING](FREE_HOSTING.md) | Anyone deploying | Compare and set up free hosting (Oracle, GCP, AWS, Hetzner) |
| [CI_CD](CI_CD.md) | DevOps setting up automation | GitHub Actions pipeline, Oracle auto-deployment |
| [ORACLE_SETUP](ORACLE_SETUP.md) | Oracle Cloud users | Detailed manual Oracle Cloud walkthrough |
| [CHANGELOG](CHANGELOG.md) | Maintainers, upgraders | Recent improvements, migration notes |

## 📋 Document Purpose Summary

### For learning the system
1. Start with [../README.md](../README.md) — project overview
2. Read [REQUIREMENTS](REQUIREMENTS.md) — what it does
3. Read [HLD](HLD.md) — how it works
4. Dive into [LLD](LLD.md) — implementation details

### For deploying to production
1. [FREE_HOSTING](FREE_HOSTING.md) — compare free hosting options
2. [ORACLE_SETUP](ORACLE_SETUP.md) — Oracle Cloud (most powerful free tier)
3. [CI_CD](CI_CD.md) — automate future deployments
4. [RUNBOOK](RUNBOOK.md) — operations and troubleshooting
5. [OBSERVABILITY](OBSERVABILITY.md) — set up monitoring

### For integrating/using the API
1. [API](API.md) — endpoint reference
2. [../postman/](../postman/) — ready-to-run requests
3. [SECURITY](SECURITY.md) — auth, rate limits

### For database work
1. [ER](ER.md) — relationships
2. [DATABASE](DATABASE.md) — schema, indexes, migrations
3. [../backend/migrations/](../backend/migrations/) — Alembic migration scripts

### For security audit
1. [SECURITY](SECURITY.md) — threat model, controls
2. [API](API.md) — auth endpoints
3. [RUNBOOK](RUNBOOK.md) — incident response

## Quick Links

- **Source code:** `../backend/app/`, `../frontend/`
- **Tests:** `../backend/tests/` (57 tests, 100% pass)
- **Docker Compose:** `../docker-compose.yml` (dev), `../docker-compose.prod.yml` (prod)
- **GitHub Actions:** `../.github/workflows/ci.yml`
- **Operations scripts:** `../ops/` (deploy, backup, restore, bootstrap)

## Contributing

When adding new features:
1. Update [REQUIREMENTS](REQUIREMENTS.md) if scope changes
2. Update [API](API.md) if adding/changing endpoints
3. Update [HLD](HLD.md) or [LLD](LLD.md) if architecture changes
4. Update [CHANGELOG](CHANGELOG.md) with what changed and why
5. Add Postman requests to `../postman/` for new endpoints

Keep docs concise. Explain **why**, not **what** (code already shows what).

## Documentation Standards

- **Audience:** Write for developers who will maintain this in 6 months
- **Conciseness:** One page > three pages. Tables > paragraphs
- **Code over comments:** Link to code rather than duplicating it
- **Diagrams:** Mermaid for flows, ASCII art for small diagrams
- **Examples:** Real examples > abstract descriptions
- **Updates:** Docs that lie are worse than no docs — keep them current

## Need Help?

| Question | Where to look |
|---|---|
| "How do I deploy this?" | [FREE_HOSTING](FREE_HOSTING.md) → pick a platform → [CI_CD](CI_CD.md) |
| "How does shortening work?" | [HLD](HLD.md) → [LLD](LLD.md) → `../backend/app/services/shortcode.py` |
| "What endpoints exist?" | [API](API.md) → `../postman/` |
| "Database is down, what do I do?" | [RUNBOOK](RUNBOOK.md) → Incident playbooks |
| "How do I add a feature?" | [LLD](LLD.md) → `../backend/tests/` → Write tests → Implement |
| "Why was X chosen over Y?" | [DECISIONS](DECISIONS.md) |

---

**All docs live here.** No documentation outside `docs/` except the root `README.md`.
