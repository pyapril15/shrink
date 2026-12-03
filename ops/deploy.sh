#!/usr/bin/env bash
# Deploy (or roll back) on the server. CI runs this over SSH; you can run it by hand too.
#     IMAGE_TAG=<git-sha> ./ops/deploy.sh      # roll forward/back to a specific build
set -euo pipefail
cd "$(dirname "$0")/.."

COMPOSE="docker compose -f docker-compose.prod.yml"
export IMAGE_TAG="${IMAGE_TAG:-latest}"

echo "Deploying image tag: $IMAGE_TAG"
$COMPOSE pull
$COMPOSE up -d --remove-orphans     # the migrate job runs first, then API/worker restart

echo "Waiting for the app to become ready..."
for i in $(seq 1 30); do
  if $COMPOSE exec -T web wget -qO- http://127.0.0.1/readyz >/dev/null 2>&1; then
    echo "Ready after ~$((i * 2))s."
    docker image prune -f >/dev/null
    exit 0
  fi
  sleep 2
done

echo "NOT healthy after 60s. Recent logs:" >&2
$COMPOSE logs --tail=50 backend migrate >&2
echo "Roll back with:  IMAGE_TAG=<previous sha> ./ops/deploy.sh" >&2
exit 1
