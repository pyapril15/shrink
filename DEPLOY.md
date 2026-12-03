# Deploy to AWS — Quick Start

Your URL shortener is ready to deploy to AWS EC2.

## What You Have

✅ **Production-ready code** (57 tests passing)  
✅ **AWS deployment guide** (complete step-by-step)  
✅ **CI/CD pipeline** (GitHub Actions → AWS auto-deploy)  
✅ **Multi-arch Docker images** (amd64 + arm64)  
✅ **Bootstrap script** (one command setup)  

**Repository:** https://github.com/pyapril15/shrink

## AWS Free Tier (12 Months)

- **EC2 t2.micro:** 1 vCPU, 1 GB RAM (750 hours/month)
- **Storage:** 30 GB SSD
- **Transfer:** 15 GB/month
- **Cost:** $0 for 12 months, then ~$10/month

## Deploy Now (3 Steps)

### 1. Launch AWS EC2 Instance

1. Sign in: https://console.aws.amazon.com/
2. **EC2** → **Launch Instance**
3. Configure:
   - **AMI:** Ubuntu Server 22.04 LTS
   - **Type:** t2.micro (free tier)
   - **Storage:** 20 GB
   - **Security Group:** Allow ports 22, 80, 443
   - **Key pair:** Create and download `.pem` file
4. Click **Launch**
5. Note the **Public IP**

**Time:** 5 minutes

### 2. Run Setup Script

```bash
# SSH to your instance
ssh -i your-key.pem ubuntu@<EC2-PUBLIC-IP>

# Install Docker
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu
# Log out and back in

# Clone repo
git clone https://github.com/pyapril15/shrink.git
cd shrink

# Run bootstrap (replace with your domain or use DuckDNS)
sudo DOMAIN=yourname.duckdns.org \
     IMAGE_PREFIX=ghcr.io/pyapril15/shrink \
     DUCKDNS_SUBDOMAIN=yourname \
     DUCKDNS_TOKEN=your-token \
     ./ops/bootstrap-aws.sh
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

## Enable Auto-Deploy (Optional)

After first deploy, enable CI/CD so every push to `main` deploys automatically:

**Follow:** [docs/CI_CD.md](docs/CI_CD.md)

**Quick version:**
1. Generate SSH key on EC2
2. Add GitHub secrets: `DEPLOY_SSH_KEY`, `DEPLOY_HOST`, `DEPLOY_USER`
3. Set GitHub variable: `DEPLOY_ENABLED=true`

Every push to `main` will test, build, and deploy in ~5 minutes.

## Documentation

| Document | Purpose |
|---|---|
| [AWS_SETUP.md](AWS_SETUP.md) | **Complete AWS deployment guide** (start here) |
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

- **Deployment issues:** [AWS_SETUP.md](AWS_SETUP.md) → Troubleshooting section
- **Operations:** [docs/RUNBOOK.md](docs/RUNBOOK.md)
- **Architecture questions:** [docs/HLD.md](docs/HLD.md)

## Project Structure

```
shrink/
├── AWS_SETUP.md           # Complete AWS guide (start here)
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
│   ├── bootstrap-aws.sh  # One-time setup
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

**Free tier (12 months):** $0  
**After 12 months:** ~$10/month

**To reduce costs after free tier:**
- Migrate to Hetzner (€4/mo for 2 CPU, 4 GB RAM)
- Optimize to t3.nano ($3.80/mo)
- Use spot instances

---

**Ready?** Open [AWS_SETUP.md](AWS_SETUP.md) and deploy in 15 minutes.
