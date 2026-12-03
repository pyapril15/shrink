# AWS Deployment Guide

Complete guide to deploy Shrink on AWS Free Tier (12 months free).

## What You Get (AWS Free Tier)

**12 months free:**
- **EC2 t2.micro:** 1 vCPU, 1 GB RAM (750 hours/month)
- **EBS:** 30 GB storage
- **Data Transfer:** 15 GB/month outbound
- **RDS (optional):** 750 hours/month db.t2.micro, 20 GB storage

**After 12 months:** ~$8-10/month for t2.micro + storage.

## Prerequisites

- AWS account (credit card required)
- Domain name (optional): Use [DuckDNS](https://www.duckdns.org/) for free `yourname.duckdns.org`
- SSH client

## Step 1: Launch EC2 Instance

### 1.1 Create EC2 Instance

1. **Sign in** to AWS Console: https://console.aws.amazon.com/
2. Navigate to **EC2** → **Instances** → **Launch Instance**

**Instance configuration:**
- **Name:** `shrink-prod`
- **AMI:** Ubuntu Server 22.04 LTS (Free tier eligible)
- **Instance type:** `t2.micro` (1 vCPU, 1 GB RAM - free tier)
- **Key pair:** Create new or use existing
  - **Important:** Download the `.pem` file and save it securely
- **Network settings:**
  - Allow SSH (port 22) from your IP
  - Allow HTTP (port 80) from anywhere (0.0.0.0/0)
  - Allow HTTPS (port 443) from anywhere (0.0.0.0/0)
- **Storage:** 20 GB gp3 (free tier: 30 GB)

3. Click **Launch Instance**
4. Wait 2-3 minutes, then note the **Public IPv4 address**

### 1.2 Configure Security Group

1. Go to **EC2** → **Security Groups**
2. Select your instance's security group
3. **Inbound rules** should have:

| Type | Protocol | Port | Source | Description |
|---|---|---|---|---|
| SSH | TCP | 22 | Your IP | SSH access |
| HTTP | TCP | 80 | 0.0.0.0/0 | HTTP traffic |
| HTTPS | TCP | 443 | 0.0.0.0/0 | HTTPS traffic |

## Step 2: Connect to Your Instance

### Windows (PowerShell)
```powershell
# Set proper permissions on the key file
icacls shrink-key.pem /inheritance:r
icacls shrink-key.pem /grant:r "$($env:USERNAME):(R)"

# Connect
ssh -i shrink-key.pem ubuntu@<PUBLIC-IP>
```

### Linux/Mac
```bash
chmod 400 shrink-key.pem
ssh -i shrink-key.pem ubuntu@<PUBLIC-IP>
```

## Step 3: Install Docker

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com | sudo sh

# Add user to docker group
sudo usermod -aG docker ubuntu

# Log out and back in for group change to take effect
exit
# SSH back in
ssh -i shrink-key.pem ubuntu@<PUBLIC-IP>

# Verify Docker works
docker --version
docker compose version
```

## Step 4: Clone and Configure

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
- Your domain: `yourdomain.com` (if you have one)
- DuckDNS: `yourname.duckdns.org` (if using DuckDNS)
- IP only: Use your EC2 public IP (HTTP only, no SSL)

## Step 5: Set Up Domain (Optional)

### Option A: Use DuckDNS (Free)

1. Go to https://www.duckdns.org/
2. Sign in with GitHub
3. Create subdomain: `yourname.duckdns.org`
4. Point it to your EC2 public IP
5. Copy your token

```bash
# Set up automatic IP updates
sudo tee /usr/local/bin/duckdns-update > /dev/null <<'SCRIPT'
#!/bin/bash
# Replace SUBDOMAIN and TOKEN with your values
SUBDOMAIN=yourname
TOKEN=your-token-here
curl -fsSL "https://www.duckdns.org/update?domains=${SUBDOMAIN}&token=${TOKEN}&ip="
SCRIPT

sudo chmod +x /usr/local/bin/duckdns-update

# Test it
sudo /usr/local/bin/duckdns-update

# Schedule updates every 5 minutes
(crontab -l 2>/dev/null; echo "*/5 * * * * /usr/local/bin/duckdns-update >/dev/null 2>&1") | crontab -
```

6. Update `.env` with your DuckDNS domain:
```bash
DOMAIN=yourname.duckdns.org
BASE_URL=https://yourname.duckdns.org
```

### Option B: Use Your Own Domain

1. Add an **A record** in your DNS pointing to EC2 public IP
2. Wait for DNS propagation (5-10 minutes)
3. Update `.env` with your domain

### Option C: Use IP Only (No SSL)

If you skip the domain, edit `docker-compose.prod.yml`:

```bash
nano docker-compose.prod.yml
```

Comment out the `caddy` service and change `web` ports to:
```yaml
  web:
    ports:
      - "80:80"  # Remove 443
```

Update `.env`:
```bash
DOMAIN=<your-ec2-ip>
BASE_URL=http://<your-ec2-ip>
```

## Step 6: Deploy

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

Wait 60 seconds for everything to start, then press `Ctrl+C` to exit logs.

## Step 7: Verify Deployment

```bash
# Check all containers are running
docker compose -f docker-compose.prod.yml ps

# Test health endpoint
curl http://localhost/health
# Expected: {"status":"ok","database":"up","cache":"up"}

# Test from outside (replace with your domain/IP)
curl https://yourname.duckdns.org/health
```

## Step 8: Create Admin User

```bash
cd ~/shrink

# First, register a user via the web UI or API
# Then promote them to admin:
docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <username>

# Verify
docker compose -f docker-compose.prod.yml exec backend python -m app.cli list-admins
```

## Step 9: Set Up Automated Backups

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

## Step 10: Enable GitHub OAuth (Optional)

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

## AWS-Specific Optimizations

### Use Elastic IP (Recommended)

By default, EC2 public IPs change when you stop/start the instance.

1. **Allocate Elastic IP:**
   - EC2 → Elastic IPs → Allocate
2. **Associate** with your instance
3. Update DNS to point to the Elastic IP
4. **Cost:** $0 when associated with a running instance

### Use RDS for PostgreSQL (Optional)

For production, consider using Amazon RDS instead of Docker PostgreSQL:

**Pros:** Automated backups, Multi-AZ, managed updates  
**Cons:** More expensive after free tier

**Free tier:** db.t2.micro, 20 GB, 750 hours/month for 12 months

**Setup:**
1. Create RDS PostgreSQL instance (db.t2.micro)
2. Update `.env`:
```bash
DATABASE_URL=postgresql+psycopg://username:password@your-rds-endpoint:5432/shrinkdb
```
3. Remove `db` service from `docker-compose.prod.yml`
4. Redeploy

### Monitor Costs

- Check **AWS Billing Dashboard** regularly
- Set up **billing alerts** for $5, $10 thresholds
- After 12 months, consider upgrading to t3.small or migrating to cheaper hosting

## Troubleshooting

| Issue | Solution |
|---|---|
| Can't SSH | Check Security Group allows port 22 from your IP |
| Can't access port 80/443 | Verify Security Group inbound rules |
| SSL certificate fails | Verify domain points to EC2 IP, check `docker compose logs caddy` |
| Database migration fails | Check logs: `docker compose -f docker-compose.prod.yml logs migrate` |
| Out of memory | t2.micro has 1 GB RAM. Reduce replicas to 1 in docker-compose.prod.yml |
| Container won't start | Check logs: `docker compose -f docker-compose.prod.yml logs <service>` |

### Low Memory Issues (t2.micro)

If you hit memory limits on t2.micro (1 GB RAM), optimize:

```yaml
# Edit docker-compose.prod.yml
backend:
  deploy:
    replicas: 1  # Reduce from 2 to 1
    resources:
      limits:
        memory: 256M  # Set memory limit
```

Also consider:
- Upgrading to t3.small (2 GB RAM, $0.0208/hour = ~$15/month)
- Moving to cheaper hosting after free tier expires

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

## CI/CD Setup

After manual deployment, automate updates via GitHub Actions. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

**Quick setup:**

1. Generate SSH key on EC2:
```bash
ssh-keygen -t ed25519 -f ~/.ssh/github_deploy -N ""
cat ~/.ssh/github_deploy.pub >> ~/.ssh/authorized_keys
cat ~/.ssh/github_deploy  # Copy this private key
```

2. Add GitHub Secrets (repo → Settings → Secrets):
   - `DEPLOY_SSH_KEY`: Private key from above
   - `DEPLOY_HOST`: EC2 public IP or Elastic IP
   - `DEPLOY_USER`: `ubuntu`
   - `DEPLOY_KNOWN_HOSTS`: `ssh-keyscan -H <ec2-ip>`

3. Add GitHub Variable:
   - `DEPLOY_ENABLED`: `true`
   - `DEPLOY_PATH`: `/home/ubuntu/shrink`

Every push to `main` will auto-deploy.

## Cost Summary

**Free tier (12 months):**
- EC2 t2.micro: 750 hours/month (1 instance 24/7)
- EBS: 30 GB
- Data transfer: 15 GB/month outbound
- **Total: $0/month** (within limits)

**After 12 months:**
- EC2 t2.micro: ~$8/month (730 hours × $0.0116/hour)
- EBS 20 GB: ~$2/month
- Data transfer: $0.09/GB over 1 GB
- **Total: ~$10-12/month**

**Cheaper alternatives after free tier:**
- Hetzner CX22: €4.95/month (2 vCPU, 4 GB RAM)
- Oracle Cloud: $0 forever (ARM free tier)
- DigitalOcean: $6/month (1 vCPU, 1 GB RAM)

## Next Steps

- ✅ Application is deployed and running
- ✅ HTTPS enabled (if using domain)
- ✅ Backups scheduled
- ✅ Admin user created

**Access your app:** https://yourname.duckdns.org (or your domain)

**Monitor:** `docker compose -f docker-compose.prod.yml ps` and `docker compose logs -f`

**Docs:** See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for CI/CD and [docs/RUNBOOK.md](docs/RUNBOOK.md) for operations.

---

**Questions?** Check [docs/RUNBOOK.md](docs/RUNBOOK.md) for troubleshooting.
