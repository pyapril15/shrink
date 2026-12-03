# Oracle Cloud Free Tier Deployment Guide

This guide walks you through deploying Shrink on Oracle Cloud's Always Free tier.

## What you get (free forever)
- 2 AMD-based Compute VMs (1/8 OCPU + 1 GB RAM each) **OR**
- 1 ARM-based Ampere A1 VM (4 OCPUs + 24 GB RAM) ← **We'll use this**
- 2 Block Volumes (200 GB total)
- 10 GB Object Storage
- Outbound data transfer up to 10 TB/month

## Prerequisites

1. **Oracle Cloud account** — Sign up at https://cloud.oracle.com/
2. **Domain name** (optional but recommended) — Get a free one at https://freedns.afraid.org/ or https://www.duckdns.org/
3. **GitHub account** — Your code is at https://github.com/pyapril15/shrink

## Step 1: Create the VM

### 1.1 Launch instance
1. Log into Oracle Cloud Console
2. **Compute** → **Instances** → **Create Instance**
3. **Name:** `shrink-prod`
4. **Image:** Ubuntu 22.04 Minimal (ARM64)
5. **Shape:** `VM.Standard.A1.Flex`
   - **OCPUs:** 4 (use the full free quota)
   - **Memory:** 24 GB
6. **Networking:**
   - Create new VCN or use existing
   - Assign a public IP
7. **SSH Keys:**
   - Generate a new key pair and download it
   - **Important:** Save the private key as `oracle-shrink.key`
8. **Boot Volume:** 100 GB (200 GB total free, save 100 GB for data/backups)
9. Click **Create**

Wait 2–3 minutes for the instance to provision. Note the **public IP address**.

### 1.2 Configure firewall (Security List)
1. Go to **Networking** → **Virtual Cloud Networks**
2. Click your VCN → **Security Lists** → **Default Security List**
3. **Add Ingress Rules:**
   - **HTTP:** Source `0.0.0.0/0`, Destination Port `80`
   - **HTTPS:** Source `0.0.0.0/0`, Destination Port `443`

## Step 2: Connect and prepare the server

### 2.1 SSH into the VM
```bash
# On Windows (PowerShell):
ssh -i oracle-shrink.key ubuntu@<PUBLIC_IP>

# On Linux/Mac:
chmod 600 oracle-shrink.key
ssh -i oracle-shrink.key ubuntu@<PUBLIC_IP>
```

### 2.2 Install Docker
```bash
# Update packages
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com | sudo sh

# Add your user to docker group
sudo usermod -aG docker ubuntu

# Log out and back in for group change to take effect
exit
# SSH back in
ssh -i oracle-shrink.key ubuntu@<PUBLIC_IP>

# Verify Docker works
docker --version
docker compose version
```

### 2.3 Open Ubuntu firewall
```bash
# Allow HTTP and HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 22/tcp
sudo ufw enable

# Check status
sudo ufw status
```

## Step 3: Deploy the application

### 3.1 Clone the repository
```bash
cd ~
git clone https://github.com/pyapril15/shrink.git
cd shrink
```

### 3.2 Create production secrets
```bash
# Generate a secure SECRET_KEY
python3 -c "import secrets; print(secrets.token_hex(32))"
# Copy the output

# Generate a secure POSTGRES_PASSWORD
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
# Copy the output

# Create .env file
nano .env
```

Paste this, replacing the placeholders:
```bash
# PostgreSQL
POSTGRES_PASSWORD=<paste-your-generated-password>

# App security
SECRET_KEY=<paste-your-generated-key>

# Domain (replace with your actual domain or IP)
DOMAIN=your-domain.com
BASE_URL=https://your-domain.com

# Docker registry (GitHub Container Registry)
IMAGE_PREFIX=ghcr.io/pyapril15/shrink
IMAGE_TAG=latest

# Optional: GitHub OAuth
# GITHUB_CLIENT_ID=
# GITHUB_CLIENT_SECRET=
```

Save with `Ctrl+O`, `Enter`, `Ctrl+X`.

### 3.3 Pull and start the services
```bash
# Pull pre-built images from GitHub Container Registry
# (These are built by CI on every push)
docker compose -f docker-compose.prod.yml pull

# Start everything
docker compose -f docker-compose.prod.yml up -d

# Check logs
docker compose -f docker-compose.prod.yml logs -f
```

Wait 30–60 seconds. You should see:
- Database migrations complete
- Backend containers healthy
- Caddy obtaining SSL certificate (if you have a domain pointed here)

Press `Ctrl+C` to exit logs.

### 3.4 Verify it's running
```bash
# Check all containers are up
docker compose -f docker-compose.prod.yml ps

# Test the API
curl http://localhost/health
# Should return: {"status":"ok","database":"up","cache":"up"}
```

## Step 4: Set up your domain (optional but recommended)

### Option A: Real domain
1. Buy a domain or use a free subdomain (DuckDNS, FreeDNS)
2. Add an **A record** pointing to your Oracle VM's public IP
3. Wait 5–10 minutes for DNS propagation
4. Caddy will automatically obtain an SSL certificate from Let's Encrypt

### Option B: Use IP only
If you skip the domain, the app will be accessible at `http://<PUBLIC_IP>` (no HTTPS).

To disable Caddy (since it requires a domain for SSL):
```bash
# Edit docker-compose.prod.yml
nano docker-compose.prod.yml

# Comment out or remove the 'caddy' service
# Change web port mapping to: "80:80" and "443:443"

# Restart
docker compose -f docker-compose.prod.yml down
docker compose -f docker-compose.prod.yml up -d
```

## Step 5: Create your first admin user

```bash
# Access the backend container
docker compose -f docker-compose.prod.yml exec backend /bin/bash

# Create a user via the API (from your browser or curl)
# Then promote them to admin:
python -m app.cli promote <username>

exit
```

## Step 6: Set up GitHub OAuth (optional)

1. Go to https://github.com/settings/developers
2. **New OAuth App**
   - **Name:** Shrink
   - **Homepage:** `https://your-domain.com`
   - **Callback URL:** `https://your-domain.com/api/v1/auth/github/callback`
3. Copy **Client ID** and **Client Secret**
4. Add to `.env`:
   ```bash
   nano .env
   # Add these lines:
   GITHUB_CLIENT_ID=<your-client-id>
   GITHUB_CLIENT_SECRET=<your-client-secret>
   ```
5. Restart:
   ```bash
   docker compose -f docker-compose.prod.yml restart backend worker
   ```

## Step 7: Enable automated backups

```bash
# Test a manual backup
./ops/backup.sh

# Check it worked
ls -lh backups/

# Schedule daily backups at 3:15 AM
crontab -e
# Add this line:
15 3 * * * cd /home/ubuntu/shrink && ./ops/backup.sh >> backups/backup.log 2>&1

# Save and exit
```

**Important:** Backups are stored on the VM. For true disaster recovery, copy them off-site:
```bash
# Example: sync to another server or S3
# Add to cron after the backup line:
30 3 * * * rsync -avz /home/ubuntu/shrink/backups/ user@backup-server:/backups/shrink/
```

## Step 8: Monitor and maintain

### Check container status
```bash
docker compose -f docker-compose.prod.yml ps
```

### View logs
```bash
# All services
docker compose -f docker-compose.prod.yml logs -f

# Just the backend
docker compose -f docker-compose.prod.yml logs -f backend

# Worker logs
docker compose -f docker-compose.prod.yml logs -f worker
```

### Update to latest version
```bash
cd ~/shrink
git pull origin main
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
```

The deployment script (`ops/deploy.sh`) does this automatically and waits for health checks.

### View metrics
If you enabled observability:
```bash
docker compose -f docker-compose.observability.yml up -d
```
Then visit:
- **Prometheus:** http://<PUBLIC_IP>:9090
- **Grafana:** http://<PUBLIC_IP>:3000 (admin/admin)

## Troubleshooting

### "Connection refused" on port 80/443
Check Oracle Cloud Security List ingress rules (Step 1.2).

### Caddy can't get SSL certificate
- Verify your domain's A record points to the public IP
- Check `docker compose -f docker-compose.prod.yml logs caddy`
- If using a `.duckdns.org` domain, it should work automatically

### Database migration fails
```bash
# Check logs
docker compose -f docker-compose.prod.yml logs migrate

# Manually run migrations
docker compose -f docker-compose.prod.yml run --rm backend alembic upgrade head
```

### Out of disk space
Oracle Free Tier gives 100 GB boot + 100 GB block volume. Check usage:
```bash
df -h
docker system df
docker system prune -a  # Remove unused images/containers
```

### High memory usage
ARM VMs have 24 GB RAM — more than enough. If you hit limits:
```bash
# Restart containers
docker compose -f docker-compose.prod.yml restart

# Check Redis memory
docker compose -f docker-compose.prod.yml exec redis redis-cli INFO memory
```

## Security checklist

- [x] Strong `SECRET_KEY` and `POSTGRES_PASSWORD` in `.env`
- [x] Firewall enabled (`ufw`) and only ports 22, 80, 443 open
- [x] SSL certificate from Let's Encrypt (via Caddy)
- [x] Database not exposed to the internet (only accessible via Docker network)
- [x] Regular backups scheduled
- [x] Non-root containers (defined in Dockerfiles)
- [ ] Consider fail2ban for SSH brute-force protection
- [ ] Consider CloudFlare for DDoS protection

## Cost
**$0/month** — Everything fits within Oracle's Always Free tier.

## Need help?
- Logs: `docker compose -f docker-compose.prod.yml logs -f`
- Health: `curl http://localhost/readyz`
- Docs: [RUNBOOK](RUNBOOK.md), [DEPLOYMENT](DEPLOYMENT.md)

Enjoy your free, production-grade URL shortener! 🎉
