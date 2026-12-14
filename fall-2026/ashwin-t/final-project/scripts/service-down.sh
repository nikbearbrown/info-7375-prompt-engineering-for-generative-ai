#!/usr/bin/env bash
# Stop everything scripts/service-up.sh started.
#
#   scripts/service-down.sh            stop the processes and the containers
#   scripts/service-down.sh --volumes  also delete the Postgres volume
#
# The run folder is never deleted. The evidence in it is the output of the
# demo, and a teardown script that quietly removed somebody's logs, traces and
# deploy history would be the worst possible default.
#
# NOT VERIFIED END TO END: the Docker daemon was not running on the machine
# this was written on, so the container half has never been executed.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SERVICE="$ROOT/service"
OUT="$SERVICE/out"

WITH_VOLUMES=0
[ "${1:-}" = "--volumes" ] && WITH_VOLUMES=1

say() { printf '%s\n' "$*"; }

# ------------------------------------------------------------- processes ---
for role in api worker; do
  pidfile="$OUT/$role.pid"
  [ -f "$pidfile" ] || continue
  pid="$(cat "$pidfile")"
  if kill -0 "$pid" 2>/dev/null; then
    say "==> stopping $role (pid $pid)"
    kill "$pid" 2>/dev/null || true
    # Give Spring its shutdown hooks: the worker logs "worker stopped" and the
    # tracer provider flushes any span still in flight. A span lost to an
    # impatient SIGKILL is a hole in the evidence.
    for _ in $(seq 1 20); do
      kill -0 "$pid" 2>/dev/null || break
      sleep 0.5
    done
    if kill -0 "$pid" 2>/dev/null; then
      say "    did not stop in 10s, sending SIGKILL"
      kill -9 "$pid" 2>/dev/null || true
    fi
  else
    say "==> $role was not running"
  fi
  rm -f "$pidfile"
done

# ------------------------------------------------------------- containers ---
if ! command -v docker >/dev/null 2>&1; then
  say "==> docker is not installed; nothing else to stop"
  exit 0
fi

if ! docker info >/dev/null 2>&1; then
  say "==> the Docker daemon is not running, so there are no containers to stop"
  say "    (any processes above were stopped)"
  exit 0
fi

if docker compose version >/dev/null 2>&1; then
  COMPOSE=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE=(docker-compose)
else
  say "==> no docker compose available; stop the containers by hand"
  exit 0
fi

if [ "$WITH_VOLUMES" -eq 1 ]; then
  say "==> stopping Postgres and Redis, and deleting the Postgres volume"
  "${COMPOSE[@]}" -f "$SERVICE/docker-compose.yml" down --volumes
else
  say "==> stopping Postgres and Redis (the Postgres volume is kept)"
  "${COMPOSE[@]}" -f "$SERVICE/docker-compose.yml" down
fi

say "==> down. Evidence left in place under $SERVICE/out/ unless you moved it."
