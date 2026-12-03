#!/usr/bin/env bash
# Restore a backup into the running database. DESTRUCTIVE: replaces current data.
#     ./ops/restore.sh backups/shortener-2026-01-01-0315.sql.gz
# Safest drill: restore into a scratch copy of the stack, never straight into production.
set -euo pipefail
cd "$(dirname "$0")/.."

FILE="${1:?usage: ops/restore.sh <backup.sql.gz>}"
COMPOSE="docker compose -f ${COMPOSE_FILE:-docker-compose.prod.yml}"

read -r -p "This REPLACES the current database with $FILE. Type 'restore' to continue: " answer
[ "$answer" = "restore" ] || { echo "Cancelled."; exit 1; }

$COMPOSE stop backend worker                                  # no writes during the restore
$COMPOSE exec -T db psql -U shortener -d postgres -c "DROP DATABASE IF EXISTS shortener WITH (FORCE);"
$COMPOSE exec -T db psql -U shortener -d postgres -c "CREATE DATABASE shortener;"
gunzip -c "$FILE" | $COMPOSE exec -T db psql -U shortener -d shortener
$COMPOSE up -d                                                # start everything again
echo "Restore finished. Check /readyz and log in to verify."
