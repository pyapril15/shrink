# Deploy to Google Cloud — Quick Start

Your URL shortener is ready to deploy to Google Cloud Free Tier.

## What You Have

✅ **Production-ready code** (57 tests passing)  
✅ **GCP deployment guide** (complete step-by-step)  
✅ **CI/CD pipeline** (GitHub Actions → GCP auto-deploy)  
✅ **Multi-arch Docker images** (amd64 + arm64)  
✅ **Bootstrap script** (one command setup)  

**Repository:** https://github.com/pyapril15/shrink

## Google Cloud Free Tier (Always Free)

- **e2-micro VM:** 1 vCPU, 1 GB RAM (us-west1/central1/east1)
- **Storage:** 30 GB standard persistent disk
- **Transfer:** 1 GB/month egress
- **Cost:** $0 forever (no expiration, not a trial)

## Deploy Now (3 Steps)

### 1. Create VM Instance

1. Go to: https://console.cloud.google.com/compute
2. **Enable** Compute Engine API (if first time)
3. Click **Create Instance**
4. Configure:
   - **Name:** `shrink-vm`
   - **Region:** `us-west1` ⚠️ (free tier regions only)
   - **Machine type:** `e2-micro` (1 GB RAM)
   - **Boot disk:** Ubuntu 22.04 LTS, 30 GB
   - **Firewall:** ✅ Allow HTTP, ✅ Allow HTTPS
5. Click **Create**
6. Note the **External IP**

**Time:** 3 minutes

### 2. SSH and Bootstrap

**Option A: Browser SSH (easiest)**
- Click the **SSH** button next to your VM

**Option B: gcloud CLI**
```bash
gcloud compute ssh shrink-vm --zone=us-west1-b
```

**Then run:**
```bash
# Install Docker
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
# Log out and back in

# Clone repo
git clone https://github.com/pyapril15/shrink.git
cd shrink

# Bootstrap (replace with your DuckDNS or domain)
sudo DOMAIN=yourname.duckdns.org \
     IMAGE_PREFIX=ghcr.io/pyapril15/shrink \
     DUCKDNS_SUBDOMAIN=yourname \
     DUCKDNS_TOKEN=your-token \
     ./ops/bootstrap-gcp.sh
```

**Time:** 5 minutes

### 3. Deploy and Create Admin

```bash
# Deploy
./ops/deploy.sh

# Create admin user (after registering via web UI)
docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <username>
```

**Time:** 2 minutes

## Access Your App

- **URL:** https://yourname.duckdns.org (or your domain)
- **Health:** `curl https://yourname.duckdns.org/health`
- **API Docs:** https://yourname.duckdns.org/docs

## Get Free HTTPS Domain

Use [DuckDNS](https://www.duckdns.org/) for free:
1. Sign in with GitHub/Google
2. Create subdomain: `yourname.duckdns.org`
3. Point it to your GCP external IP
4. Copy the token
5. Use it in the bootstrap command above

## Enable Auto-Deploy (Optional)

After first deploy, enable CI/CD so every push to `main` deploys automatically:

**Follow:** [docs/CI_CD.md](docs/CI_CD.md)

**Quick version:**
1. Generate SSH key on VM
2. Add GitHub secrets: `DEPLOY_SSH_KEY`, `DEPLOY_HOST`, `DEPLOY_USER`
3. Set GitHub variable: `DEPLOY_ENABLED=true`

Every push to `main` will test, build, and deploy in ~5 minutes.

## Documentation

| Document | Purpose |
|---|---|
| [GCP_SETUP.md](GCP_SETUP.md) | **Complete GCP deployment guide** (start here) |
| [docs/CI_CD.md](docs/CI_CD.md) | Automate deployments via GitHub Actions |
| [docs/HLD.md](docs/HLD.md) | Architecture and system design |
| [docs/API.md](docs/API.md) | API endpoints and schemas |
| [docs/RUNBOOK.md](docs/RUNBOOK.md) | Operations and troubleshooting |

**Full docs:** See [docs/README.md](docs/README.md)

## Common Tasks

```bash
# Update application
cd ~/shrink
git pull origin main
./ops/deploy.sh

# View logs
docker compose -f docker-compose.prod.yml logs -f backend

# Backup database
./ops/backup.sh

# Check status
docker compose -f docker-compose.prod.yml ps
```

## Need Help?

- **Deployment issues:** [GCP_SETUP.md](GCP_SETUP.md) → Troubleshooting section
- **Operations:** [docs/RUNBOOK.md](docs/RUNBOOK.md)
- **Architecture questions:** [docs/HLD.md](docs/HLD.md)

## Project Structure

```
shrink/
├── GCP_SETUP.md           # Complete GCP guide (start here)
├── DEPLOY.md              # This file (quick start)
├── README.md              # Project overview
│
├── docs/                  # Documentation
│   ├── HLD.md            # Architecture
│   ├── API.md            # API reference
│   ├── CI_CD.md          # Automated deployment
│   └── ...               # 8 more docs
│
├── backend/               # FastAPI Python
├── frontend/              # React + Vite
├── ops/                   # Deploy scripts
│   ├── bootstrap-gcp.sh  # One-time setup
│   ├── deploy.sh         # Deploy/update
│   ├── backup.sh         # Backup database
│   └── restore.sh        # Restore database
│
└── .github/workflows/     # CI/CD pipeline
    └── ci.yml
```

## What's Included

**Backend:**
- FastAPI (Python 3.12+)
- SQLAlchemy 2.0 ORM
- PostgreSQL 16
- Redis 7 (cache + events)
- JWT + OAuth (GitHub)
- RBAC (admin/user roles)
- Rate limiting
- Audit log

**Frontend:**
- React 18 + Vite
- Real-time WebSocket
- Mobile-responsive

**DevOps:**
- Docker Compose
- Multi-arch images (amd64 + arm64)
- GitHub Actions CI/CD
- Caddy (auto-SSL)
- nginx (gateway)
- Prometheus metrics
- Health checks

**Security:**
- HTTPS (auto Let's Encrypt)
- Password hashing (Argon2)
- SSRF prevention
- Non-root containers
- Rate limiting
- Audit log

## Cost

**Always free:** $0/month forever (within free tier limits)

**Free tier includes:**
- e2-micro: 730 hours/month (1 VM 24/7)
- 30 GB disk
- 1 GB egress/month
- 5 GB snapshots

---

**Ready?** Open [GCP_SETUP.md](GCP_SETUP.md) and deploy in 10 minutes.
