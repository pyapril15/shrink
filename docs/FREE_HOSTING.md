# Free Hosting Options

This project can run on **any Linux VPS with Docker**. Here are the best free options (no credit card charges).

## Comparison

| Provider | VM Specs | Storage | Traffic | Limitations | Best For |
|---|---|---|---|---|---|
| **Oracle Cloud** | 4 CPU, 24 GB RAM (ARM) | 200 GB | 10 TB/month | Credit card required (verification only) | Production — most powerful free tier |
| **Google Cloud** | 1 vCPU, 0.6 GB RAM (x86) | 30 GB | 1 GB/month egress | Needs active GCP account | Small personal projects |
| **AWS Free Tier** | 1 vCPU, 1 GB RAM (x86) | 30 GB | 15 GB/month egress | **12 months only** | Learning/testing |
| **Azure Free** | 1 vCPU, 1 GB RAM (x86) | 64 GB | 15 GB/month egress | **12 months only** | Learning/testing |
| **Hetzner Cloud** | Trial €20 credit | 20 GB | 20 TB | Paid after trial | Production (cheapest paid: €4/mo) |
| **Any Linux VPS** | Varies | Varies | Varies | — | Anywhere with Docker |

## Recommended: Oracle Cloud Always Free

**What you get forever (no expiration):**
- **VM:** 4 ARM CPUs + 24 GB RAM (or 2× smaller AMD VMs)
- **Storage:** 200 GB block volumes
- **Network:** 10 TB outbound/month
- **IP:** 2 public IPv4

**Setup:** Follow [ORACLE_SETUP.md](ORACLE_SETUP.md)

**Why choose this:**
- Most powerful free tier
- No time limit (Always Free vs 12-month trials)
- Enough resources to run the full stack + monitoring
- ARM support = modern, efficient

**Drawbacks:**
- Requires credit card (but won't charge)
- ARM-only free tier (we build multi-arch images, so it works)
- Complex firewall setup (Oracle Security List + iptables)

---

## Alternative: Google Cloud Free Tier

**What you get forever:**
- **VM:** 1 vCPU (x86), 0.6 GB RAM
- **Storage:** 30 GB standard persistent disk
- **Network:** 1 GB North America → worldwide/month

**Can it run Shrink?** ⚠️ **Barely.** 0.6 GB RAM is tight for Postgres + Redis + API + Worker.

**Setup steps:**
1. Create Google Cloud account
2. Create Compute Engine instance:
   - **Region:** us-west1, us-central1, or us-east1 (free tier regions)
   - **Machine type:** e2-micro (0.6 GB RAM)
   - **Image:** Ubuntu 22.04 LTS
   - **Firewall:** Allow HTTP/HTTPS
3. SSH to VM: `gcloud compute ssh <instance-name>`
4. Install Docker:
   ```bash
   curl -fsSL https://get.docker.com | sudo sh
   sudo usermod -aG docker $USER
   ```
5. Clone and deploy:
   ```bash
   git clone https://github.com/pyapril15/shrink.git
   cd shrink
   sudo DOMAIN=<your-domain> IMAGE_PREFIX=ghcr.io/pyapril15/shrink ./ops/bootstrap-oracle.sh
   ./ops/deploy.sh
   ```

**Recommended tweaks for 0.6 GB RAM:**
- Remove API replica (1 instead of 2):
  ```yaml
  # docker-compose.prod.yml
  backend:
    deploy:
      replicas: 1  # down from 2
  ```
- Skip observability stack (Prometheus + Grafana)

---

## Alternative: AWS/Azure Free Tier (12 Months)

**AWS EC2 t2.micro:** 1 vCPU, 1 GB RAM  
**Azure B1S:** 1 vCPU, 1 GB RAM

**Setup is identical to Google Cloud** (see above), but:
- **Important:** Free tier expires after 12 months
- After expiration: ~$8–10/month
- Good for learning, not permanent hosting

**Setup AWS:**
1. Launch EC2 t2.micro (Ubuntu 22.04)
2. Security Group: allow ports 22, 80, 443
3. Connect: `ssh -i key.pem ubuntu@<public-ip>`
4. Follow "Install Docker" and "Clone and deploy" from Google Cloud section

**Setup Azure:**
1. Create VM: B1S (Ubuntu 22.04)
2. Networking: allow ports 22, 80, 443
3. Connect: `ssh azureuser@<public-ip>`
4. Follow same steps

---

## Alternative: Any VPS (DigitalOcean, Linode, Vultr, Hetzner)

**Minimum requirements:**
- 1 GB RAM (2 GB recommended)
- 1 CPU (2 CPUs recommended)
- 20 GB storage
- Ubuntu 20.04+ or Debian 11+

**Cheapest options (paid):**
- **Hetzner:** €4.15/month (2 vCPU, 4 GB RAM, 40 GB) — best value
- **Vultr:** $6/month (1 vCPU, 1 GB RAM, 25 GB)
- **DigitalOcean:** $6/month (1 vCPU, 1 GB RAM, 25 GB)
- **Linode:** $5/month (1 vCPU, 1 GB RAM, 25 GB)

**Setup (all identical):**
```bash
# 1. SSH to your VPS
ssh root@<your-ip>

# 2. Install Docker
curl -fsSL https://get.docker.com | sh

# 3. Clone repo
git clone https://github.com/pyapril15/shrink.git
cd shrink

# 4. Bootstrap (generates secrets, sets up firewall, cron)
sudo DOMAIN=<your-domain> IMAGE_PREFIX=ghcr.io/pyapril15/shrink ./ops/bootstrap-oracle.sh

# 5. Deploy
./ops/deploy.sh

# 6. Create admin user
docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <username>
```

---

## Domain Options (Free)

You need a domain for HTTPS (Caddy auto-SSL). Options:

| Provider | Type | Setup |
|---|---|---|
| **DuckDNS** | Free subdomain (`name.duckdns.org`) | Register, add token to `bootstrap-oracle.sh` |
| **FreeDNS** | Free subdomain | Register, point A record to your IP |
| **Cloudflare** | Free DNS (bring your own domain) | Add domain, change nameservers |
| **Namecheap/Google Domains** | Paid domain (~$10/year) | Buy domain, add A record |

**Recommendation:** Use DuckDNS for free projects, buy a short domain (`.to`, `.link`, `.is`) for real use.

**DuckDNS setup:**
1. Go to https://www.duckdns.org/
2. Sign in with GitHub
3. Create subdomain: `yourname.duckdns.org`
4. Copy your token
5. When running `bootstrap-oracle.sh`, add:
   ```bash
   sudo DOMAIN=yourname.duckdns.org \
        IMAGE_PREFIX=ghcr.io/pyapril15/shrink \
        DUCKDNS_SUBDOMAIN=yourname \
        DUCKDNS_TOKEN=<your-token> \
        ./ops/bootstrap-oracle.sh
   ```

---

## Skip Domain (HTTP Only, No SSL)

If you don't want a domain, you can run on `http://<your-ip>`:

1. Skip the `DOMAIN` variable in bootstrap
2. Edit `docker-compose.prod.yml` to remove Caddy:
   ```yaml
   # Comment out or delete the 'caddy' service
   # Change 'web' ports to: "80:80"
   ```
3. Set `.env`:
   ```bash
   DOMAIN=<your-ip>
   BASE_URL=http://<your-ip>
   ```
4. Deploy: `./ops/deploy.sh`

**Trade-off:** No HTTPS = browsers warn, passwords sent in cleartext, GitHub OAuth won't work.

---

## CI/CD with Any Platform

The GitHub Actions deploy job works with **any VPS**, not just Oracle. 

Setup (see [CI_CD.md](CI_CD.md)):
1. Generate SSH key on your VPS
2. Add `DEPLOY_SSH_KEY`, `DEPLOY_HOST`, `DEPLOY_USER` to GitHub secrets
3. Set `DEPLOY_ENABLED=true` variable

Every push to `main` will SSH to your VPS and run `ops/deploy.sh`.

---

## Recommendation Summary

| Use Case | Hosting | Domain | Cost |
|---|---|---|---|
| **Learning/Portfolio** | Oracle Cloud Always Free | DuckDNS | $0 |
| **Production (personal)** | Hetzner CX11 | Namecheap .link | €4 + $10/year |
| **Production (startup)** | DigitalOcean/AWS/GCP | Cloudflare managed | $12–50/month |
| **Testing CI/CD** | Any VPS with 1 GB RAM | IP only (no SSL) | Varies |

**Start with Oracle Cloud + DuckDNS = completely free, fully functional.**

If you outgrow it or Oracle's free tier policy changes, the entire stack migrates to any VPS in ~10 minutes (same Docker Compose files, same setup script).

---

**Next:** Choose a platform and follow the setup steps above, or use [ORACLE_SETUP.md](ORACLE_SETUP.md) for detailed Oracle Cloud walkthrough.
