#!/usr/bin/env bash
# Starts project-local Postgres (5433) and Redis (6380). Usage: dev-db.sh [start|stop]
set -euo pipefail
data="$(cd "$(dirname "$0")/.." && pwd)/.data"

if [[ "${1:-start}" == "stop" ]]; then
  pg_ctl -D "$data/pg" stop
  redis-cli -p 6380 shutdown nosave
  exit
fi

mkdir -p "$data/redis"
[[ -d "$data/pg" ]] || initdb -D "$data/pg" -U app --auth=trust >/dev/null
pg_ctl -D "$data/pg" status >/dev/null ||
  pg_ctl -D "$data/pg" -l "$data/pg.log" -o "-p 5433 -h 127.0.0.1 -k ''" -w start
psql -h 127.0.0.1 -p 5433 -U app -d postgres -tAc "select 1 from pg_database where datname='interviewer'" |
  grep -q 1 || createdb -h 127.0.0.1 -p 5433 -U app interviewer
redis-cli -p 6380 ping >/dev/null 2>&1 ||
  redis-server --port 6380 --bind 127.0.0.1 --dir "$data/redis" --daemonize yes >/dev/null
echo "Postgres on 5433, Redis on 6380"
