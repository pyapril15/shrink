# Google Cloud Deployment Guide

Complete guide to deploy Shrink on Google Cloud Free Tier (always free, no expiration).

## What You Get (Always Free)

**Free forever:**
- **e2-micro VM:** 1 vCPU, 1 GB RAM (us-west1, us-central1, us-east1)
- **Storage:** 30 GB standard persistent disk
- **Snapshots:** 5 GB
- **Data Transfer:** 1 GB/month from North America to all regions (excluding China/Australia)
- **Cloud Storage:** 5 GB

**No credit card charges.** This is permanently free, not a trial.

## Prerequisites

- Google account (Gmail)
- Domain name (optional): Use [DuckDNS](https://www.duckdns.org/) for free `yourname.duckdns.org`

## Step 1: Create Google Cloud Project

### 1.1 Set Up Project

1. Go to: https://console.cloud.google.com/
2. Click **Select a project** → **New Project**
3. **Project name:** `shrink-prod` (or any name)
4. Click **Create**
5. Wait 10 seconds, then select the project

### 1.2 Enable Compute Engine API

1. Go to: https://console.cloud.google.com/compute
2. Click **Enable** (if prompted)
3. Wait 1-2 minutes for API to activate

## Step 2: Launch VM Instance

### 2.1 Create Instance

1. **Compute Engine** → **VM instances** → **Create Instance**

**Configuration:**
- **Name:** `shrink-vm`
- **Region:** `us-west1` (Oregon) ⚠️ **Free tier regions only:**
  - `us-west1` (Oregon)
  - `us-central1` (Iowa)
  - `us-east1` (South Carolina)
- **Zone:** Any (e.g., `us-west1-b`)
- **Machine type:**
  - **Series:** E2
  - **Machine type:** `e2-micro` (1 vCPU, 1 GB RAM) ✅ **Free tier eligible**
- **Boot disk:**
  - Click **Change**
  - **Operating system:** Ubuntu
  - **Version:** Ubuntu 22.04 LTS (x86/64)
  - **Boot disk type:** Standard persistent disk
  - **Size:** 30 GB (free tier limit)
  - Click **Select**
- **Firewall:**
  - ✅ Allow HTTP traffic
  - ✅ Allow HTTPS traffic

2. Click **Create**
3. Wait 1-2 minutes
4. Note the **External IP** address

### 2.2 Configure Firewall Rules

1. Click the hamburger menu → **VPC network** → **Firewall**
2. Click **Create Firewall Rule**

**Rule 1: Allow HTTP**
- **Name:** `allow-http`
- **Targets:** All instances in the network
- **Source IP ranges:** `0.0.0.0/0`
- **Protocols and ports:** TCP `80`
- Click **Create**

**Rule 2: Allow HTTPS**
- **Name:** `allow-https`
- **Targets:** All instances in the network
- **Source IP ranges:** `0.0.0.0/0`
- **Protocols and ports:** TCP `443`
- Click **Create**

SSH (port 22) is already allowed by default.

### 2.3 Reserve Static IP (Recommended)

By default, external IPs change if you stop/start the VM.

1. **VPC network** → **IP addresses** → **Reserve External Static Address**
2. **Name:** `shrink-ip`
3. **Region:** Same as your VM (e.g., `us-west1`)
4. **Attached to:** Select your VM (`shrink-vm`)
5. Click **Reserve**

**Cost:** $0 when attached to a running VM (free tier).

## Step 3: Connect to Your Instance

### Option A: Browser SSH (Easiest)

1. Go to **Compute Engine** → **VM instances**
2. Click **SSH** button next to your instance
3. Browser SSH window opens automatically

### Option B: gcloud CLI (Local Terminal)

```bash
# Install gcloud CLI: https://cloud.google.com/sdk/docs/install

# Authenticate
gcloud auth login

# Set project
gcloud config set project shrink-prod

# SSH
gcloud compute ssh shrink-vm --zone=us-west1-b
```

### Option C: SSH Key (Advanced)

```bash
# Generate key
ssh-keygen -t ed25519 -f ~/.ssh/gcp-shrink -C "your-email@example.com"

# Add public key to GCP
# Compute Engine → Metadata → SSH Keys → Add SSH Key
# Paste contents of ~/.ssh/gcp-shrink.pub

# Connect
ssh -i ~/.ssh/gcp-shrink your-username@<EXTERNAL-IP>
```

## Step 4: Install Docker

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com | sudo sh

# Add user to docker group
sudo usermod -aG docker $USER

# Apply group change (log out and back in)
exit
# SSH back in (use the same method as Step 3)
```

Verify Docker works:
```bash
docker --version
docker compose version
```

## Step 5: Clone and Configure

```bash
# Clone repository
git clone https://github.com/pyapril15/shrink.git
cd shrink

# Generate secrets
export SECRET_KEY=$(openssl rand -hex 32)
export POSTGRES_PASSWORD=$(openssl rand -hex 16)

# Create .env file
cat > .env <<EOF
# PostgreSQL
POSTGRES_USER=shortener
POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
POSTGRES_DB=shortener
DATABASE_URL=postgresql+psycopg://shortener:${POSTGRES_PASSWORD}@db:5432/shortener

# Redis
REDIS_URL=redis://redis:6379/0

# App security
SECRET_KEY=${SECRET_KEY}

# Domain (replace with your domain or IP)
DOMAIN=<your-domain-or-ip>
BASE_URL=https://<your-domain-or-ip>

# Docker images
IMAGE_PREFIX=ghcr.io/pyapril15/shrink
IMAGE_TAG=latest

# Optional: GitHub OAuth
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=

# Rate limiting
RATE_LIMIT_ENABLED=true

# Trust proxy headers (Caddy sets X-Forwarded-For)
TRUST_PROXY_HEADERS=true
EOF

# Secure the .env file
chmod 600 .env
```

**Important:** Replace `<your-domain-or-ip>` with:
- Your domain: `yourdomain.com`
- DuckDNS: `yourname.duckdns.org` (see Step 6)
- IP only: Use your GCP external IP (HTTP only, no SSL)

## Step 6: Set Up Domain (Optional but Recommended)

### Option A: Use DuckDNS (Free HTTPS)

1. Go to https://www.duckdns.org/
2. Sign in with GitHub/Google
3. Create subdomain: `yourname.duckdns.org`
4. Point it to your GCP external IP
5. Copy your token

```bash
# Set up automatic IP updates (every 5 minutes)
sudo tee /usr/local/bin/duckdns-update > /dev/null <<'SCRIPT'
#!/bin/bash
# Replace with your values
SUBDOMAIN=yourname
TOKEN=your-token-here
curl -fsSL "https://www.duckdns.org/update?domains=${SUBDOMAIN}&token=${TOKEN}&ip="
SCRIPT

sudo chmod +x /usr/local/bin/duckdns-update

# Test it
sudo /usr/local/bin/duckdns-update
# Should output: OK

# Schedule updates
(crontab -l 2>/dev/null; echo "*/5 * * * * /usr/local/bin/duckdns-update >/dev/null 2>&1") | crontab -
```

Update `.env`:
```bash
nano .env
# Change:
DOMAIN=yourname.duckdns.org
BASE_URL=https://yourname.duckdns.org
```

### Option B: Use Your Own Domain

1. Add an **A record** in your DNS pointing to GCP external IP
2. Wait 5-10 minutes for DNS propagation
3. Update `.env` with your domain

### Option C: Use IP Only (No SSL)

If you skip the domain, you won't have HTTPS. Edit `docker-compose.prod.yml`:

```bash
nano docker-compose.prod.yml
```

Comment out the `caddy` service and change `web` ports:
```yaml
  web:
    ports:
      - "80:80"  # Remove 443
```

Update `.env`:
```bash
DOMAIN=<your-gcp-ip>
BASE_URL=http://<your-gcp-ip>
```

## Step 7: Deploy

```bash
cd ~/shrink

# Pull images from GitHub Container Registry
docker compose -f docker-compose.prod.yml pull

# Start all services
docker compose -f docker-compose.prod.yml up -d

# Check logs (wait for migrations to complete)
docker compose -f docker-compose.prod.yml logs -f

# Should see:
# - "Database is up"
# - "Applied migrations"
# - "Uvicorn running"
```

Wait 60 seconds, then press `Ctrl+C` to exit logs.

## Step 8: Verify Deployment

```bash
# Check all containers are running
docker compose -f docker-compose.prod.yml ps

# Test health endpoint
curl http://localhost/health
# Expected: {"status":"ok","database":"up","cache":"up"}

# Test from outside (replace with your domain/IP)
curl https://yourname.duckdns.org/health
```

**From your browser:**
- Visit `https://yourname.duckdns.org`
- Should load the React app

## Step 9: Create Admin User

```bash
cd ~/shrink

# First, register a user via the web UI or API
# Then promote them to admin:
docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <username>

# Verify
docker compose -f docker-compose.prod.yml exec backend python -m app.cli list-admins
```

## Step 10: Set Up Automated Backups

```bash
# Test backup script
./ops/backup.sh

# Check backup was created
ls -lh backups/

# Schedule daily backups at 3:15 AM
(crontab -l 2>/dev/null; echo "15 3 * * * cd $HOME/shrink && ./ops/backup.sh >> backups/backup.log 2>&1") | crontab -

# Verify cron job
crontab -l
```

## Step 11: Enable GitHub OAuth (Optional)

1. Register OAuth app at https://github.com/settings/developers
   - **Homepage URL:** `https://yourname.duckdns.org`
   - **Callback URL:** `https://yourname.duckdns.org/api/v1/auth/github/callback`

2. Copy Client ID and Secret

3. Update `.env`:
```bash
nano .env
# Add:
GITHUB_CLIENT_ID=your_client_id
GITHUB_CLIENT_SECRET=your_client_secret
```

4. Restart services:
```bash
docker compose -f docker-compose.prod.yml restart backend worker
```

## GCP-Specific Optimizations

### Monitor Free Tier Usage

1. Go to **Billing** → **Reports**
2. Filter by **SKU** to see what's being used
3. Set up **budgets and alerts** for $1, $5 thresholds

**Free tier limits:**
- e2-micro: 730 hours/month (1 VM running 24/7)
- Disk: 30 GB standard persistent
- Egress: 1 GB/month from North America

### Upgrade if Needed

If 1 GB RAM is too tight:

**Option 1:** Upgrade to e2-small (2 GB RAM)
- **Cost:** ~$13/month
- **How:** Stop VM → Edit → Change machine type → Start

**Option 2:** Use Cloud Run (serverless)
- **Free tier:** 2 million requests/month, 360,000 GB-seconds
- **Better for:** Low traffic, bursty workloads

### Use Cloud Storage for Backups

Store backups off-instance:

```bash
# Install gcloud CLI on VM (should be pre-installed)
gcloud auth login

# Create bucket (5 GB free)
gsutil mb -l us-west1 gs://shrink-backups-$RANDOM

# Upload backups
gsutil cp backups/*.sql.gz gs://your-bucket-name/

# Schedule daily backup to Cloud Storage
(crontab -l; echo "30 3 * * * gsutil cp $HOME/shrink/backups/*.sql.gz gs://your-bucket-name/") | crontab -
```

## Troubleshooting

| Issue | Solution |
|---|---|
| Can't SSH | Check firewall allows port 22, verify VM is running |
| Can't access port 80/443 | Verify firewall rules allow HTTP/HTTPS from `0.0.0.0/0` |
| SSL certificate fails | Verify domain points to GCP IP, check `docker compose logs caddy` |
| Database migration fails | Check logs: `docker compose -f docker-compose.prod.yml logs migrate` |
| Out of memory | e2-micro has 1 GB RAM. Reduce replicas to 1 in docker-compose.prod.yml |
| Container won't start | Check logs: `docker compose -f docker-compose.prod.yml logs <service>` |
| "Permission denied" Docker | Make sure you logged out and back in after adding user to docker group |

### Low Memory Issues (e2-micro)

If you hit memory limits on e2-micro (1 GB RAM), optimize:

```yaml
# Edit docker-compose.prod.yml
backend:
  deploy:
    replicas: 1  # Reduce from 2 to 1
    resources:
      limits:
        memory: 256M  # Set memory limit
```

Also consider upgrading to e2-small (2 GB RAM, ~$13/month).

## Common Tasks

### Update Application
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

### Restart Services
```bash
docker compose -f docker-compose.prod.yml restart backend worker
```

### Stop Everything
```bash
docker compose -f docker-compose.prod.yml down
```

### Clean Up Docker
```bash
docker system prune -a -f
```

### Stop VM (Save Costs if Needed)
```bash
# From GCP Console: Compute Engine → VM instances → Stop
# Or via gcloud:
gcloud compute instances stop shrink-vm --zone=us-west1-b
```

**Note:** External IP will change unless you reserved a static IP (Step 2.3).

## CI/CD Setup

After manual deployment, automate updates via GitHub Actions. See [docs/CI_CD.md](docs/CI_CD.md).

**Quick setup:**

1. Generate SSH key on VM:
```bash
ssh-keygen -t ed25519 -f ~/.ssh/github_deploy -N ""
cat ~/.ssh/github_deploy.pub >> ~/.ssh/authorized_keys
cat ~/.ssh/github_deploy  # Copy this private key
```

2. Add GitHub Secrets (repo → Settings → Secrets):
   - `DEPLOY_SSH_KEY`: Private key from above
   - `DEPLOY_HOST`: GCP external IP (or static IP)
   - `DEPLOY_USER`: Your GCP username (usually your email prefix)
   - `DEPLOY_KNOWN_HOSTS`: `ssh-keyscan -H <gcp-ip>`

3. Add GitHub Variables:
   - `DEPLOY_ENABLED`: `true`
   - `DEPLOY_PATH`: `/home/<your-username>/shrink`

Every push to `main` will auto-deploy.

## Cost Summary

**Always Free:**
- e2-micro VM: 730 hours/month (1 instance 24/7)
- 30 GB standard persistent disk
- 5 GB snapshots
- 1 GB egress/month (North America to worldwide)
- **Total: $0/month forever**

**If you exceed free tier:**
- Additional egress: $0.12/GB (after 1 GB)
- Upgrade to e2-small: ~$13/month
- Snapshots over 5 GB: $0.026/GB/month

**Recommended setup: $0/month** (stay within free tier limits).

## Next Steps

- ✅ Application is deployed and running
- ✅ HTTPS enabled (if using domain)
- ✅ Backups scheduled
- ✅ Admin user created

**Access your app:** https://yourname.duckdns.org (or your domain)

**Monitor:** `docker compose -f docker-compose.prod.yml ps` and `docker compose logs -f`

**Docs:** See [docs/CI_CD.md](docs/CI_CD.md) for CI/CD and [docs/RUNBOOK.md](docs/RUNBOOK.md) for operations.

---

**Questions?** Check [docs/RUNBOOK.md](docs/RUNBOOK.md) for troubleshooting.
