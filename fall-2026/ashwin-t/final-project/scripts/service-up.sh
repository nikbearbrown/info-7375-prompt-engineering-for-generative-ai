#!/usr/bin/env bash
# Bring up the TraceCase demo service: Postgres + Redis in Docker, then the
# API and the worker on the host from one jar.
#
#   scripts/service-up.sh                      default run folder, no faults
#   FAULT_STALE_CACHE=true scripts/service-up.sh
#   TRACECASE_RUN_DIR=/tmp/run1 scripts/service-up.sh
#
# Every fault environment variable is listed in service/README.md and is passed
# straight through to both processes by this script.
#
# NOT VERIFIED END TO END: the Docker daemon was not running on the machine
# this was written on, so the container half has never been executed. The
# daemon check, the argument handling and the failure messages below were run.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SERVICE="$ROOT/service"
OUT="$SERVICE/out"
JAR="$SERVICE/target/service-0.0.1-SNAPSHOT.jar"

API_PORT="${API_PORT:-8080}"
WORKER_PORT="${WORKER_PORT:-8081}"
RUN_DIR="${TRACECASE_RUN_DIR:-$SERVICE/out/run}"

mkdir -p "$OUT"

say()  { printf '%s\n' "$*"; }
fail() { printf '%s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------- docker ---
if ! command -v docker >/dev/null 2>&1; then
  fail "docker is not installed, and this service needs Postgres and Redis.
Install Docker Desktop, or point the service at your own Postgres and Redis:
  POSTGRES_URL=jdbc:postgresql://host:5432/tracecase REDIS_HOST=host scripts/service-up.sh"
fi

if ! docker info >/dev/null 2>&1; then
  fail "The Docker daemon is not running, so Postgres and Redis cannot start.

  Start Docker Desktop (or 'colima start'), wait for it to say it is running,
  then run this script again.

  Nothing has been started, and nothing has been changed.
  To check:  docker info"
fi

# docker compose (v2 plugin) or docker-compose (v1 binary)
if docker compose version >/dev/null 2>&1; then
  COMPOSE=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE=(docker-compose)
else
  fail "Neither 'docker compose' nor 'docker-compose' is available.
Install the Docker Compose plugin and run this script again."
fi

say "==> starting Postgres and Redis"
"${COMPOSE[@]}" -f "$SERVICE/docker-compose.yml" up -d

say "==> waiting for both to report healthy"
deadline=$(( $(date +%s) + 90 ))
while :; do
  unhealthy=0
  for name in tracecase-postgres tracecase-redis; do
    state="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$name" 2>/dev/null || echo missing)"
    [ "$state" = "healthy" ] || unhealthy=1
  done
  [ "$unhealthy" -eq 0 ] && break
  if [ "$(date +%s)" -ge "$deadline" ]; then
    fail "Postgres or Redis did not become healthy within 90s.
  Look at:  ${COMPOSE[*]} -f $SERVICE/docker-compose.yml logs
  Tear down with: scripts/service-down.sh"
  fi
  sleep 2
done

# ------------------------------------------------------------------ build ---
if [ ! -f "$JAR" ]; then
  say "==> building the jar (first run only)"
  (cd "$SERVICE" && ./mvnw -q -DskipTests package)
fi

# ------------------------------------------------------------------ start ---
# A previous run's processes would write into the same log files and make the
# line numbers in anybody's citations meaningless. Refuse rather than double up.
for role in api worker; do
  pidfile="$OUT/$role.pid"
  if [ -f "$pidfile" ] && kill -0 "$(cat "$pidfile")" 2>/dev/null; then
    fail "A $role process is already running (pid $(cat "$pidfile")).
Run scripts/service-down.sh first."
  fi
done

mkdir -p "$RUN_DIR"
say "==> run folder: $RUN_DIR"

start_role() {
  local role="$1" port="$2"
  TRACECASE_ROLE="$role" \
  TRACECASE_RUN_DIR="$RUN_DIR" \
  SERVER_PORT="$port" \
  nohup java -jar "$JAR" > "$OUT/$role.console.log" 2>&1 &
  echo $! > "$OUT/$role.pid"
  say "==> $role started on port $port (pid $(cat "$OUT/$role.pid"))"
}

start_role api "$API_PORT"
start_role worker "$WORKER_PORT"

say "==> waiting for the API to answer"
deadline=$(( $(date +%s) + 60 ))
until curl -fsS "http://localhost:$API_PORT/actuator/health" >/dev/null 2>&1; do
  if [ "$(date +%s)" -ge "$deadline" ]; then
    fail "The API did not answer on http://localhost:$API_PORT within 60s.
  Look at:  $OUT/api.console.log
  Tear down with: scripts/service-down.sh"
  fi
  sleep 1
done

cat <<EOF

TraceCase demo service is up.

  read a price      curl -s http://localhost:$API_PORT/price/sku-884
  queue an update   curl -s -X POST http://localhost:$API_PORT/price/sku-884 \\
                      -H 'content-type: application/json' -d '{"price":"24.99"}'
  fault state       curl -s http://localhost:$API_PORT/admin/faults
  evidence          $RUN_DIR
  console logs      $OUT/api.console.log, $OUT/worker.console.log
  stop everything   scripts/service-down.sh
EOF
