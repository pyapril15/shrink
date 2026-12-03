#!/usr/bin/env bash
# One-time setup of a fresh Ubuntu server (written for Oracle Cloud Always Free, works on any Ubuntu).
# Run it from inside the cloned repository, with sudo:
#
#   sudo DOMAIN=cairn.duckdns.org \
#        IMAGE_PREFIX=ghcr.io/youruser/yourrepo \
#        DUCKDNS_SUBDOMAIN=cairn DUCKDNS_TOKEN=xxxxxxxx \
#        ./ops/bootstrap-oracle.sh
#
# DUCKDNS_* are optional (skip them if you own a domain). Safe to run again.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Run with sudo:  sudo DOMAIN=... IMAGE_PREFIX=... ./ops/bootstrap-oracle.sh" >&2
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
apt-get install -y ca-certificates curl git openssl cron iptables-persistent unattended-upgrades
dpkg-reconfigure -f noninteractive unattended-upgrades || true

# ---------------------------------------------------------------- 2. Docker
if ! command -v docker >/dev/null 2>&1; then
  say "Installing Docker (official script, supports ARM)"
  curl -fsSL https://get.docker.com | sh
fi
usermod -aG docker "$APP_USER"
systemctl enable --now docker

# ---------------------------------------------------------------- 3. open ports 80 and 443
# Oracle's Ubuntu images ship an iptables rule that REJECTs everything not explicitly allowed.
# (The cloud-side rule in the Oracle console is a SEPARATE thing: see docs/ORACLE.md.)
open_port() {
  local port="$1"
  if iptables -C INPUT -p tcp --dport "$port" -m conntrack --ctstate NEW -j ACCEPT 2>/dev/null; then
    return
  fi
  local reject_line
  reject_line="$(iptables -L INPUT --line-numbers -n | awk '/REJECT/ {print $1; exit}')"
  if [ -n "$reject_line" ]; then
    iptables -I INPUT "$reject_line" -p tcp --dport "$port" -m conntrack --ctstate NEW -j ACCEPT   # before the REJECT
  else
    iptables -A INPUT -p tcp --dport "$port" -m conntrack --ctstate NEW -j ACCEPT
  fi
}
say "Opening ports 80 and 443 in the server firewall"
open_port 80
open_port 443
netfilter-persistent save

# ---------------------------------------------------------------- 4. DuckDNS (free hostname), optional
if [ -n "${DUCKDNS_SUBDOMAIN:-}" ] && [ -n "${DUCKDNS_TOKEN:-}" ]; then
  say "Setting up DuckDNS for ${DUCKDNS_SUBDOMAIN}.duckdns.org"
  umask 077
  printf 'DUCKDNS_SUBDOMAIN=%s\nDUCKDNS_TOKEN=%s\n' "$DUCKDNS_SUBDOMAIN" "$DUCKDNS_TOKEN" > /etc/duckdns.env
  cat > /usr/local/bin/duckdns-update <<'SCRIPT'
#!/usr/bin/env bash
# Tells DuckDNS this server's current public IP (empty ip= means "the address this request comes from")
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
  : "${DOMAIN:?Set DOMAIN, e.g. DOMAIN=cairn.duckdns.org}"
  : "${IMAGE_PREFIX:?Set IMAGE_PREFIX, e.g. IMAGE_PREFIX=ghcr.io/youruser/yourrepo (lowercase)}"
  say "Creating .env with freshly generated secrets"
  umask 077
  cat > "$ENV_FILE" <<ENV
POSTGRES_PASSWORD=$(openssl rand -hex 16)
SECRET_KEY=$(openssl rand -hex 32)
DOMAIN=${DOMAIN}
IMAGE_PREFIX=$(echo "$IMAGE_PREFIX" | tr '[:upper:]' '[:lower:]')
IMAGE_TAG=latest
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
ENV
  chown "$APP_USER":"$APP_USER" "$ENV_FILE"
fi

# ---------------------------------------------------------------- 6. daily backup job
say "Scheduling the daily database backup (03:15)"
mkdir -p "$APP_DIR/backups"
chown -R "$APP_USER":"$APP_USER" "$APP_DIR/backups"
CRON_LINE="15 3 * * * cd $APP_DIR && ./ops/backup.sh >> backups/backup.log 2>&1"
( sudo -u "$APP_USER" crontab -l 2>/dev/null | grep -vF "ops/backup.sh"; echo "$CRON_LINE" ) | sudo -u "$APP_USER" crontab -

cat <<DONE

Server is ready. Next, as user '$APP_USER' (log out and back in first so the docker group applies):

  cd $APP_DIR
  docker login ghcr.io -u <your-github-user>     # only if your GitHub packages are private
  ./ops/deploy.sh                                # first deploy
  docker compose -f docker-compose.prod.yml exec backend python -m app.cli promote <your-username>

Also remember the cloud-side firewall: add ingress rules for TCP 80 and 443 in the Oracle console (docs/ORACLE.md).
DONE
