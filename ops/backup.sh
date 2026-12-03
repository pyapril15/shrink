#!/usr/bin/env bash
# Database backup: compressed SQL dump, old ones deleted. Run daily from cron:
#     15 3 * * *  cd /opt/shrink && ./ops/backup.sh >> backups/backup.log 2>&1
# A backup that never left the server is not a backup: also copy ./backups off-site
# (see docs/RUNBOOK.md) and PRACTISE restoring it.
set -euo pipefail
cd "$(dirname "$0")/.."

COMPOSE="docker compose -f ${COMPOSE_FILE:-docker-compose.prod.yml}"
KEEP_DAYS="${KEEP_DAYS:-14}"
mkdir -p backups
FILE="backups/shortener-$(date +%Y-%m-%d-%H%M).sql.gz"

$COMPOSE exec -T db pg_dump -U shortener --no-owner shortener | gzip > "$FILE"

# An empty or truncated file would look like success. Refuse it.
if [ "$(stat -c%s "$FILE")" -lt 1000 ]; then
  echo "Backup looks too small, something went wrong: $FILE" >&2
  rm -f "$FILE"
  exit 1
fi

find backups -name 'shortener-*.sql.gz' -mtime +"$KEEP_DAYS" -delete
echo "$(date -Is) backup ok: $FILE ($(du -h "$FILE" | cut -f1))"
