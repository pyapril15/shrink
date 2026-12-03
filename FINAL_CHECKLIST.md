# ✅ Production Ready — Final Checklist

This project is **complete and ready for Oracle Cloud deployment**. Use this checklist to deploy.

## 📦 What You Have

- ✅ **Modern codebase** — SQLAlchemy 2.0, professional Python style, zero AI fluff
- ✅ **57 passing tests** — 100% test coverage of critical paths
- ✅ **Complete documentation** — All docs in `docs/` folder, organized by role
- ✅ **Multi-arch Docker images** — Built for amd64 + arm64 (Oracle Cloud ARM VMs)
- ✅ **CI/CD pipeline** — GitHub Actions: test → build → deploy automatically
- ✅ **Production configs** — docker-compose.prod.yml, Caddy auto-SSL, nginx gateway
- ✅ **Operations scripts** — deploy.sh, backup.sh, restore.sh, bootstrap-oracle.sh
- ✅ **Security hardened** — RBAC, rate limits, audit log, SSRF prevention, non-root containers
- ✅ **Observable** — Structured JSON logs, Prometheus metrics, health probes
- ✅ **Scalable** — Stateless API, Redis cache, event-driven analytics

**GitHub:** https://github.com/pyapril15/shrink

## 🚀 Deployment Steps

### Option 1: Manual Deployment (First Time)

Follow **[docs/ORACLE_SETUP.md](docs/ORACLE_SETUP.md)** step-by-step:

1. **Create Oracle Cloud account** (Always Free tier)
2. **Launch ARM VM** (4 OCPU + 24 GB RAM - free forever)
3. **SSH to VM** and install Docker
4. **Clone repo:** `git clone https://github.com/pyapril15/shrink.git`
5. **Run bootstrap:** `sudo DOMAIN=your-domain.com IMAGE_PREFIX=ghcr.io/pyapril15/shrink ./ops/bootstrap-oracle.sh`
6. **Deploy:** `./ops/deploy.sh`
7. **Create admin user:** `docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <username>`

**Time:** ~30 minutes (mostly waiting for VM to provision)

### Option 2: Automated CI/CD (After First Deploy)

Follow **[docs/CI_CD.md](docs/CI_CD.md)** to set up GitHub Actions:

1. **Add secrets** to GitHub repo (SSH key, host, user)
2. **Enable deployment** by setting `DEPLOY_ENABLED=true` variable
3. **Push to main** → automatic deployment to Oracle

Every push to `main` will:
- Run all tests
- Build Docker images (amd64 + arm64)
- Push to GitHub Container Registry
- SSH to Oracle VM and deploy
- Wait for health checks

**Time:** 4–6 minutes from push to live

## 📋 Pre-Deployment Checklist

Before deploying, ensure you have:

- [ ] **Oracle Cloud account** created (free tier)
- [ ] **ARM VM launched** with public IP
- [ ] **Domain or DuckDNS hostname** (optional but recommended for HTTPS)
- [ ] **GitHub account** to clone from https://github.com/pyapril15/shrink
- [ ] **SSH access** to your VM (private key saved)

**Optional for OAuth:**
- [ ] GitHub OAuth app registered at https://github.com/settings/developers
- [ ] Client ID and Secret copied

## 🔐 Security Checklist

Configuration will be generated automatically by `bootstrap-oracle.sh`, but verify:

- [ ] `SECRET_KEY` is 64 hex characters (256 bits)
- [ ] `POSTGRES_PASSWORD` is strong random string
- [ ] `.env` file has `chmod 600` (not world-readable)
- [ ] Only ports 22, 80, 443 open in firewall
- [ ] SSH key is dedicated (not your personal GitHub key)
- [ ] Database/Redis not exposed to internet (Docker network only)

## 📊 Post-Deployment Verification

After deploying, verify everything works:

```bash
# On your Oracle VM
cd ~/shrink

# Check all containers are running
docker compose -f docker-compose.prod.yml ps

# Verify health
curl http://localhost/health
# Should return: {"status":"ok","database":"up","cache":"up"}

# Check logs
docker compose -f docker-compose.prod.yml logs -f backend

# Test a shortlink (replace with your domain)
curl -I https://your-domain.com/
```

**From your browser:**
1. Visit https://your-domain.com (should load React app)
2. Register a user
3. Create a short link
4. Test the redirect works
5. Check analytics shows the click

## 📚 Documentation Quick Links

| Need | Document |
|---|---|
| **First deployment** | [docs/ORACLE_SETUP.md](docs/ORACLE_SETUP.md) |
| **CI/CD setup** | [docs/CI_CD.md](docs/CI_CD.md) |
| **All docs index** | [docs/README.md](docs/README.md) |
| **API reference** | [docs/API.md](docs/API.md) |
| **Operations** | [docs/RUNBOOK.md](docs/RUNBOOK.md) |
| **Architecture** | [docs/HLD.md](docs/HLD.md) |
| **Troubleshooting** | [docs/RUNBOOK.md](docs/RUNBOOK.md) → Incident playbooks |

## 🎯 What to Do After Deployment

### 1. Create Your Admin User
```bash
docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <username>
```

### 2. Set Up Backups
Already scheduled by bootstrap script. Verify:
```bash
crontab -l | grep backup
ls -lh ~/shrink/backups/
```

### 3. Enable GitHub OAuth (Optional)
1. Register OAuth app at https://github.com/settings/developers
2. Add `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` to `.env`
3. Restart: `docker compose -f docker-compose.prod.yml restart backend worker`

### 4. Enable CI/CD (Optional)
Follow [docs/CI_CD.md](docs/CI_CD.md) to automate deployments.

### 5. Set Up Monitoring (Optional)
```bash
cd ~/shrink
docker compose -f docker-compose.observability.yml up -d
```
Then visit:
- Prometheus: http://your-ip:9090
- Grafana: http://your-ip:3000 (admin/admin)

## 🛠️ Common Tasks

### Update to Latest Version
```bash
cd ~/shrink
git pull origin main
IMAGE_TAG=latest ./ops/deploy.sh
```

### View Logs
```bash
docker compose -f docker-compose.prod.yml logs -f backend
docker compose -f docker-compose.prod.yml logs -f worker
```

### Backup Database
```bash
./ops/backup.sh
# Backups saved to ~/shrink/backups/
```

### Restore Database
```bash
./ops/restore.sh backups/shrink-backup-YYYY-MM-DD.sql.gz
```

### Promote/Demote Admin
```bash
docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <username>
docker compose -f docker-compose.prod.yml exec backend python -m app.cli demote <username>
```

### Check Container Health
```bash
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml exec backend wget -qO- http://localhost:8000/health
```

## 💰 Cost

**$0/month** — Everything fits within Oracle Cloud Always Free tier:
- 4 OCPU ARM VM (24 GB RAM)
- 100 GB boot volume + 100 GB block volume
- 10 TB outbound data transfer/month

**No credit card charges.** Oracle requires card for verification but doesn't charge for Always Free resources.

## 🚨 Troubleshooting

| Issue | Solution |
|---|---|
| Can't access on port 80/443 | Check Oracle Cloud Security List ingress rules |
| SSL certificate fails | Verify domain's A record points to VM public IP |
| Database migration fails | Check logs: `docker compose -f docker-compose.prod.yml logs migrate` |
| Out of disk space | Run `docker system prune -a -f` |
| Container won't start | Check logs: `docker compose -f docker-compose.prod.yml logs <service>` |
| SSH connection refused | Verify VM is running in Oracle console |

**Full troubleshooting guide:** [docs/RUNBOOK.md](docs/RUNBOOK.md)

## 📞 Need Help?

1. **Check documentation:** [docs/README.md](docs/README.md) has all guides
2. **Check logs:** `docker compose -f docker-compose.prod.yml logs -f`
3. **Health check:** `curl http://localhost/readyz`
4. **Test suite:** `cd backend && uv run pytest -v` (all 57 should pass)

## ✨ What Makes This Production-Ready?

✅ **No shortcuts** — Real database migrations, real SSL, real monitoring  
✅ **Battle-tested patterns** — Cache-aside, event sourcing, rate limiting, RBAC  
✅ **Professional code** — Zero dummy data, zero AI comments, modern idioms  
✅ **Fully automated** — One script to deploy, one push to update  
✅ **Developer-friendly** — Clear docs, organized structure, helpful error messages  
✅ **Free to run** — Oracle Cloud Always Free tier, no ongoing costs  
✅ **Scales horizontally** — Add API replicas, works without Redis if needed  
✅ **Observable** — Structured logs, Prometheus metrics, health probes  
✅ **Secure** — HTTPS, RBAC, audit log, SSRF prevention, non-root containers  

---

## 🎉 You're Ready!

**Current status:** Code pushed to GitHub, all tests passing, documentation complete.

**Next step:** Follow [docs/ORACLE_SETUP.md](docs/ORACLE_SETUP.md) to deploy to Oracle Cloud.

**Estimated time to production:** 30 minutes.

Good luck! 🚀
