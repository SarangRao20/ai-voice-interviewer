#!/usr/bin/env bash
# Run the local interview platform in one terminal (Bash 4.3+).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

if [[ ! -f backend/.env ]]; then
  (umask 077 && cp -n backend/.env.example backend/.env)
  echo "Created backend/.env. Add GNANI_API_KEY before running a voice interview."
fi

./scripts/dev-db.sh
(cd backend && uv sync --locked)
(cd frontend && pnpm install --frozen-lockfile)

# Give each server its own process group so its reload workers stop with it.
servers=()
cleanup() {
  trap - EXIT INT TERM
  for pid in "${servers[@]}"; do
    kill -TERM -- "-$pid" 2>/dev/null || true
  done
  wait || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

set -m
(cd backend && exec uv run --no-sync --env-file .env celery -A app.interview.reports:celery worker --concurrency=1 --loglevel=INFO) &
servers+=("$!")
(cd backend && exec uv run --no-sync --env-file .env uvicorn app.main:app --reload --host 127.0.0.1 --port 8000) &
servers+=("$!")
(cd frontend && exec pnpm exec next dev --hostname 127.0.0.1 --port 3000) &
servers+=("$!")
set +m

echo "Starting http://localhost:3000 (API at http://127.0.0.1:8000). Press Ctrl+C to stop the servers and report worker."
wait -n "${servers[@]}"
