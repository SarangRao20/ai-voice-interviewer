#!/usr/bin/env bash
# Runs on the VM from CI/CD after the new commit is checked out: pulls the images CI built for it,
# restarts what changed and waits for the API to answer over HTTPS.
# Usage: vm-deploy.sh <previous-commit> <image-repo> <registry-user>, registry token on stdin.
set -euo pipefail
cd "$(dirname "$0")"
prev=$1
export IMAGE_REPO=$2 IMAGE_TAG
IMAGE_TAG=$(git rev-parse HEAD)

docker login ghcr.io --username "$3" --password-stdin >/dev/null
trap 'docker logout ghcr.io >/dev/null' EXIT
docker compose --env-file .env pull --quiet backend frontend

# Only containers whose image or settings changed restart. A restart ends live calls, which resume
# from their last saved turn when the browser reconnects.
docker compose --env-file .env up -d --no-build --remove-orphans

# Caddy reads its file through a bind mount that still points at the old copy after git replaces it.
if ! git diff --quiet "$prev" HEAD -- Caddyfile; then
  docker compose --env-file .env up -d --force-recreate caddy
fi

domain=$(sed -n 's/^DOMAIN=//p' .env)
curl --fail --silent --show-error --retry 30 --retry-delay 2 --retry-all-errors \
  "https://$domain/api/health" >/dev/null
echo "Deployed $IMAGE_TAG at https://$domain"

# Keep a few days of images for a manual rollback and drop the rest; the disk is 29 GB.
docker image prune --all --force --filter "until=72h" >/dev/null
