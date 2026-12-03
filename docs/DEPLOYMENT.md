# Deployment

Google Cloud e2-micro setup: [../GCP_SETUP.md](../GCP_SETUP.md). CI/CD configuration: [CI_CD.md](CI_CD.md). This document explains deployment options and architecture.

## Environments
| | Local dev | Local full stack | Production |
|---|---|---|---|
| How | `docker compose up -d db redis` + `uvicorn --reload` + `npm run dev` | `docker compose up --build` | `docker compose -f docker-compose.prod.yml up -d` on a VPS |
| Database | Postgres container | Postgres container | Postgres container (or managed) |
| Config | `backend/.env` | `.env` | `.env` on the server |
| HTTPS | no | no | Caddy, automatic certificates |
| Replicas | 1 | API ×2 | API ×2 |
| Images | none | built locally | built by CI, pulled from the registry |

Tests use SQLite and no Redis, so they run anywhere with no setup.

## CI/CD pipeline
```mermaid
flowchart LR
  push["git push / pull request"] --> t["backend tests"]
  push --> m["migrations on real Postgres"]
  push --> f["frontend build"]
  t --> p["publish images to GHCR (main only)"]
  m --> p
  f --> p
  p --> d["deploy over SSH (opt-in)"]
  d --> r["server: pull, migrate, restart, health check"]
```
- Pull requests run the three checks only. Merging to `main` also builds and publishes images tagged `latest` and the commit SHA.
- **Migration job:** `alembic upgrade head` → `alembic check` (models and migrations agree) → `downgrade base` → `upgrade head` on real PostgreSQL.
- **Deploy:** SSH to the server (pinned host key, dedicated key) and run `ops/deploy.sh`, which pulls, runs the migration job, restarts, and waits for `/readyz`. If it never becomes ready it prints logs and exits non-zero (the job fails).
- **Rollback:** `IMAGE_TAG=<older sha> ./ops/deploy.sh`. Migrations are forward-only in production: write backwards-compatible migrations (add columns before using them; remove them a release later).

## DNS, HTTPS and networking
1. **DNS:** an `A` record `short.example.com → server IP`. Caddy needs this to prove ownership to Let's Encrypt.
2. **Firewall:** only 22, 80, 443 open. Postgres and Redis have no published ports in production; they live on the private Docker network.
3. **TLS:** Caddy obtains and renews certificates itself and redirects HTTP → HTTPS. Keep the `caddy_data` volume.
4. **Inside:** Caddy → nginx gateway (`web`) → API replicas (Docker DNS round-robin, re-resolved every 10 s) → Postgres/Redis.
5. **Client IP:** Caddy sets `X-Forwarded-For`; the gateway trusts private ranges (`set_real_ip_from`) and overwrites the header it passes on; the API trusts it only when `TRUST_PROXY_HEADERS=true`.
6. **HTTP versions / compression:** Caddy serves HTTP/2 and HTTP/3 and gzip with no configuration.

## Without buying a domain
- **Free hostname:** DuckDNS gives `name.duckdns.org` and an HTTP API to point it at an IP. Caddy obtains the HTTPS certificate for it exactly as for a paid domain. Set `DOMAIN=name.duckdns.org`; nothing else changes.
- **Free server:** Oracle Cloud Always Free is the only permanent free VM with enough resources for this Compose stack (card required for verification; allowance and policies change, check before relying on it). CI publishes `linux/arm64` images so the stack runs on its ARM machines.
- **Why not free PaaS (Render, etc.):** they run single services, free web services sleep after idle time, and free databases expire, which doesn't suit an API + worker + Redis + Postgres stack.
- **No server at all:** run the stack on your laptop and expose it with a tunnel (for example `cloudflared tunnel --url http://localhost:8080`) for demos. The random URL changes each time, so set `BASE_URL` to it. Fine for an interview, not for a permanent site.
- **Trade-off:** `cairn.duckdns.org/4c92` is a longer short link than `cairn.to/4c92`. For a portfolio that's fine; buy a short domain when it becomes a real product.

## Secrets and configuration
Local: `.env` files. CI: GitHub Actions secrets. Server: `.env` (chmod 600). 

**Required production secrets:**
- `POSTGRES_PASSWORD` — Generate with `openssl rand -hex 16`
- `SECRET_KEY` — Generate with `openssl rand -hex 32`
- `DOMAIN` — Your domain or DuckDNS hostname
- `IMAGE_PREFIX` — Your GHCR path (e.g., `ghcr.io/username/shrink`)
- Optional: `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` for OAuth

Full configuration reference in [LLD](LLD.md#configuration). Setup instructions in [../GCP_SETUP.md](../GCP_SETUP.md) and [CI_CD.md](CI_CD.md).

## Cloud mapping
The same architecture on managed services (what you'd say in an interview):

| Component | Self-hosted here | AWS | GCP | Azure |
|---|---|---|---|---|
| API + worker containers | Docker Compose | ECS Fargate / App Runner | Cloud Run | Container Apps |
| Gateway / TLS / load balancer | nginx + Caddy | ALB + ACM | Cloud Load Balancing | Application Gateway / Front Door |
| PostgreSQL | container | RDS (Multi-AZ, read replicas) | Cloud SQL | Azure Database for PostgreSQL |
| Redis | container | ElastiCache | Memorystore | Azure Cache for Redis |
| Queue upgrade | Redis Streams | SQS / Kinesis / MSK | Pub/Sub | Service Bus / Event Hubs |
| Static frontend + CDN | nginx | S3 + CloudFront | Cloud Storage + CDN | Blob Storage + Front Door |
| Secrets | `.env` | Secrets Manager | Secret Manager | Key Vault |
| Metrics / logs | Prometheus / Docker logs | CloudWatch / Managed Prometheus | Cloud Monitoring | Azure Monitor |
| Container registry | GHCR | ECR | Artifact Registry | ACR |
| Orchestration | Compose | EKS | GKE | AKS |

## Kubernetes
`deploy/k8s/` contains reference manifests: namespace and config, a **migration Job**, API Deployment with liveness/readiness probes + rolling updates + a **HorizontalPodAutoscaler**, worker Deployment, web Deployment, Service and an Ingress with cert-manager TLS.
They are **not tested against a live cluster**. Use kind or minikube to try them. Compose is the right tool for one server; Kubernetes pays off with several servers, autoscaling needs, or a team that already runs it.
Mapping: Compose `replicas` → Deployment replicas/HPA · `migrate` service → Job · `healthcheck` → probes · Caddy → Ingress + cert-manager · named volumes → managed database/PersistentVolumes.

## CDN
The SPA's hashed assets are served with a one-year cache header, so a CDN can cache them forever. To add one: point your DNS at Cloudflare (proxy on) in front of Caddy. Keep `/api/*` uncached (the default for non-static paths). Short-link redirects could be cached at the edge for 5 to 60 seconds, which would trade accurate click counting for speed, so it is not enabled.

## Scaling vertically vs horizontally
Vertical: bigger server (simplest, one command, has a ceiling and a single point of failure). Horizontal: more API/worker containers (needs a stateless app: yes, here). Order of operations in [HLD](HLD.md#how-this-scales).
