#!/usr/bin/env bash
# AWS-specific one-time setup script for Ubuntu on EC2
# Run from inside the cloned repository:
#
#   sudo DOMAIN=your-domain.com IMAGE_PREFIX=ghcr.io/youruser/shrink ./ops/bootstrap-aws.sh
#
# Optional: DUCKDNS_SUBDOMAIN=yourname DUCKDNS_TOKEN=xxx for free DNS
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Run with sudo: sudo DOMAIN=... IMAGE_PREFIX=... ./ops/bootstrap-aws.sh" >&2
  exit 1
fi

APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
APP_USER="${SUDO_USER:-ubuntu}"
ENV_FILE="$APP_DIR/.env"
export DEBIAN_FRONTEND=noninteractive

say() { printf '\n==> %s\n' "$*"; }

# ---------------------------------------------------------------- 1. packages
say "Installing base packages and automatic security updates"
apt-get update -y
apt-get install -y ca-certificates curl git openssl cron
apt-get install -y unattended-upgrades
dpkg-reconfigure -f noninteractive unattended-upgrades || true

# ---------------------------------------------------------------- 2. Docker
if ! command -v docker >/dev/null 2>&1; then
  say "Installing Docker"
  curl -fsSL https://get.docker.com | sh
fi
usermod -aG docker "$APP_USER"
systemctl enable --now docker

# ---------------------------------------------------------------- 3. Firewall (UFW on AWS Ubuntu)
if command -v ufw >/dev/null 2>&1; then
  say "Configuring UFW firewall (allow 22, 80, 443)"
  ufw --force enable
  ufw allow 22/tcp comment 'SSH'
  ufw allow 80/tcp comment 'HTTP'
  ufw allow 443/tcp comment 'HTTPS'
  ufw reload
fi

# ---------------------------------------------------------------- 4. DuckDNS (optional free hostname)
if [ -n "${DUCKDNS_SUBDOMAIN:-}" ] && [ -n "${DUCKDNS_TOKEN:-}" ]; then
  say "Setting up DuckDNS for ${DUCKDNS_SUBDOMAIN}.duckdns.org"
  umask 077
  printf 'DUCKDNS_SUBDOMAIN=%s\nDUCKDNS_TOKEN=%s\n' "$DUCKDNS_SUBDOMAIN" "$DUCKDNS_TOKEN" > /etc/duckdns.env
  cat > /usr/local/bin/duckdns-update <<'SCRIPT'
#!/usr/bin/env bash
. /etc/duckdns.env
curl -fsS "https://www.duckdns.org/update?domains=${DUCKDNS_SUBDOMAIN}&token=${DUCKDNS_TOKEN}&ip="
echo
SCRIPT
  chmod 755 /usr/local/bin/duckdns-update
  echo '*/5 * * * * root /usr/local/bin/duckdns-update >> /var/log/duckdns.log 2>&1' > /etc/cron.d/duckdns
  chmod 644 /etc/cron.d/duckdns
  RESULT="$(/usr/local/bin/duckdns-update || true)"
  echo "DuckDNS answered: ${RESULT:-nothing}  (expected: OK)"
fi

# ---------------------------------------------------------------- 5. .env with generated secrets
if [ -f "$ENV_FILE" ]; then
  say ".env already exists: leaving it untouched"
else
  : "${DOMAIN:?Set DOMAIN, e.g. DOMAIN=yourname.duckdns.org}"
  : "${IMAGE_PREFIX:?Set IMAGE_PREFIX, e.g. IMAGE_PREFIX=ghcr.io/youruser/shrink (lowercase)}"
  say "Creating .env with freshly generated secrets"
  umask 077
  cat > "$ENV_FILE" <<EOF
# PostgreSQL
POSTGRES_USER=shortener
POSTGRES_PASSWORD=$(openssl rand -hex 16)
POSTGRES_DB=shortener
DATABASE_URL=postgresql+psycopg://shortener:\$(POSTGRES_PASSWORD)@db:5432/shortener

# Redis
REDIS_URL=redis://redis:6379/0

# App security
SECRET_KEY=$(openssl rand -hex 32)

# Domain
DOMAIN=${DOMAIN}
BASE_URL=https://${DOMAIN}

# Docker images
IMAGE_PREFIX=$(echo "$IMAGE_PREFIX" | tr '[:upper:]' '[:lower:]')
IMAGE_TAG=latest

# Optional: GitHub OAuth
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=

# Rate limiting
RATE_LIMIT_ENABLED=true

# Trust proxy headers (Caddy sets X-Forwarded-For)
TRUST_PROXY_HEADERS=true
EOF
  chown "$APP_USER":"$APP_USER" "$ENV_FILE"
fi

# ---------------------------------------------------------------- 6. daily backup job
say "Scheduling the daily database backup (03:15 AM)"
mkdir -p "$APP_DIR/backups"
chown -R "$APP_USER":"$APP_USER" "$APP_DIR/backups"
CRON_LINE="15 3 * * * cd $APP_DIR && ./ops/backup.sh >> backups/backup.log 2>&1"
( sudo -u "$APP_USER" crontab -l 2>/dev/null | grep -vF "ops/backup.sh"; echo "$CRON_LINE" ) | sudo -u "$APP_USER" crontab -

cat <<DONE

✅ AWS EC2 server is ready.

Next steps (as user '$APP_USER'):

  1. Log out and back in (for docker group to apply)
  2. cd $APP_DIR
  3. docker login ghcr.io -u <your-github-user>  # only if packages are private
  4. ./ops/deploy.sh                             # first deployment
  5. docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <username>

Your .env is at: $ENV_FILE

Domain: ${DOMAIN}
Access: https://${DOMAIN} (after deploy)

DONE
