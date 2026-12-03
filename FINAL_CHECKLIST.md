# ✅ Production Ready — Final Checklist

The project is complete. All tests pass, all docs are in `docs/`. Deploy to any Linux VPS.

**GitHub:** https://github.com/pyapril15/shrink

## What You Have

- ✅ **Modern codebase** — SQLAlchemy 2.0, professional Python, zero fluff
- ✅ **57 passing tests** — full coverage of critical paths
- ✅ **Multi-arch Docker images** — amd64 + arm64 (ARM VMs, Raspberry Pi, x86 VPS)
- ✅ **CI/CD pipeline** — GitHub Actions: test → build → deploy on every push to main
- ✅ **Production configs** — docker-compose.prod.yml, Caddy auto-SSL, nginx gateway
- ✅ **Operations scripts** — deploy.sh, backup.sh, restore.sh, bootstrap-oracle.sh
- ✅ **Security** — RBAC, rate limits, audit log, SSRF prevention, non-root containers
- ✅ **Observable** — Structured JSON logs, Prometheus metrics, health probes
- ✅ **Documentation** — All docs in `docs/`, organized by role

## Hosting Options (Free)

**Pick any. The setup steps are the same.**

| Platform | Specs | Free Forever? | Effort |
|---|---|---|---|
| **Oracle Cloud** | 4 CPU, 24 GB RAM (ARM) | ✅ Yes (card required for verification) | Medium — complex firewall |
| **Google Cloud** | 1 CPU, 0.6 GB RAM | ✅ Yes (small VM) | Low |
| **AWS EC2** | 1 CPU, 1 GB RAM | ⚠️ 12 months only | Low |
| **Hetzner CX22** | 2 CPU, 4 GB RAM | ❌ €4/month | Low |
| **Any Linux VPS** | Varies | Depends on provider | Low |

See **[docs/FREE_HOSTING.md](docs/FREE_HOSTING.md)** for setup steps on each platform.

**Free domain:** Use [DuckDNS](https://www.duckdns.org/) (`yourname.duckdns.org`) for HTTPS.

## Deploy on Any VPS (3 Steps)

Once you have a VM running Ubuntu 20.04+ with SSH access:

```bash
# 1. SSH to your server
ssh ubuntu@<your-server-ip>

# 2. Install Docker and bootstrap the app (generates secrets, sets up firewall, cron)
curl -fsSL https://get.docker.com | sudo sh && sudo usermod -aG docker $USER
# Log out and back in, then:
git clone https://github.com/pyapril15/shrink.git && cd shrink
sudo DOMAIN=<your-domain> IMAGE_PREFIX=ghcr.io/pyapril15/shrink ./ops/bootstrap-oracle.sh

# 3. Deploy and create admin user
./ops/deploy.sh
docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <username>
```

**Time:** 15–30 minutes depending on VM provisioning speed.

## Enable Automated CI/CD

After first deploy, automate all future deployments:

1. Add these **GitHub Secrets** (Settings → Secrets and variables → Actions):

   | Secret | Value |
   |---|---|
   | `DEPLOY_SSH_KEY` | Private SSH key for your server |
   | `DEPLOY_KNOWN_HOSTS` | Output of `ssh-keyscan -H <your-ip>` |
   | `DEPLOY_HOST` | Your server IP |
   | `DEPLOY_USER` | SSH user (e.g., `ubuntu`) |

2. Add this **GitHub Variable**: `DEPLOY_ENABLED` = `true`

3. Add `DEPLOY_PATH` variable = `/home/ubuntu/shrink`

Every push to `main` now tests, builds, and deploys automatically in ~5 minutes. See **[docs/CI_CD.md](docs/CI_CD.md)**.

## Security Checklist

- [ ] `SECRET_KEY` is 64 hex characters (`openssl rand -hex 32`)
- [ ] `POSTGRES_PASSWORD` is a strong random string
- [ ] `.env` file is `chmod 600`
- [ ] Only ports 22, 80, 443 open in firewall
- [ ] Database and Redis not reachable from internet
- [ ] SSH uses key auth, not password

## Post-Deployment Verification

```bash
# Health check
curl http://localhost/health
# Expected: {"status":"ok","database":"up","cache":"up"}

# All containers running
docker compose -f docker-compose.prod.yml ps
```

From your browser:
1. Visit your domain (React app loads)
2. Register a user and create a short link
3. Test the redirect
4. Check analytics shows the click

## Common Tasks

```bash
# Update to latest
git pull origin main && IMAGE_TAG=latest ./ops/deploy.sh

# Backup database
./ops/backup.sh

# View logs
docker compose -f docker-compose.prod.yml logs -f backend

# Promote admin
docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <username>
```

## Documentation Index

| Need | Document |
|---|---|
| **Choose a hosting platform** | [docs/FREE_HOSTING.md](docs/FREE_HOSTING.md) |
| **Oracle Cloud walkthrough** | [docs/ORACLE_SETUP.md](docs/ORACLE_SETUP.md) |
| **CI/CD configuration** | [docs/CI_CD.md](docs/CI_CD.md) |
| **All docs by role** | [docs/README.md](docs/README.md) |
| **API reference** | [docs/API.md](docs/API.md) |
| **Troubleshooting** | [docs/RUNBOOK.md](docs/RUNBOOK.md) |
| **Architecture** | [docs/HLD.md](docs/HLD.md) |
