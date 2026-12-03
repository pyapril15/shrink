# Documentation

Documentation for local development of Shrink with SQLite and optional Upstash Redis REST.

## Getting Started

| Document | Contents |
|---|---|
| [../README.md](../README.md) | Local development quick start |
| [LOCAL_SETUP](LOCAL_SETUP.md) | Local SQLite, optional Upstash, Docker, and migrations |
| [RAILWAY_DEPLOYMENT](RAILWAY_DEPLOYMENT.md) | Railway production setup with Supabase PostgreSQL |
| [DOCKER_HUB](DOCKER_HUB.md) | Published public images and pull commands |
| [REQUIREMENTS](REQUIREMENTS.md) | Project requirements and constraints |

## Architecture & Data

| Document | Contents |
|---|---|
| [HLD](HLD.md) | Local application architecture |
| [LLD](LLD.md) | Modules, classes, and request flows |
| [DATABASE](DATABASE.md) | Schema, indexes, constraints, and migrations |
| [API](API.md) | REST endpoints and WebSocket protocol |

## Security & Observability

| Document | Contents |
|---|---|
| [SECURITY](SECURITY.md) | Authentication, authorization, and local secret handling |
| [OBSERVABILITY](OBSERVABILITY.md) | Local logs, metrics, and health endpoints |

## Quick links

| Task | Document |
|---|---|
| Start the local stack and run migrations | [LOCAL_SETUP](LOCAL_SETUP.md) |
| Pull the published images | [DOCKER_HUB](DOCKER_HUB.md) |
| Understand architecture | [HLD](HLD.md) → [LLD](LLD.md) |
| Use the API | [API](API.md) |
| Inspect the schema | [DATABASE](DATABASE.md) |

## Contributing

- Update [REQUIREMENTS](REQUIREMENTS.md) when product behavior changes.
- Update [API](API.md) when an endpoint changes.
- Add or update tests for behavior changes.
- Keep documentation focused on the local development workflow.
