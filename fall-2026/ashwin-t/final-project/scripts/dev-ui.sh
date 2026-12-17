#!/usr/bin/env bash
# Start the read-only adapter and the console together (C-014).
#
# Two processes on purpose: the adapter is Python standard library and serves
# the evidence tree read-only on loopback; the console is a Vite dev server
# that proxies /api to it. Neither can write anything. Approval, release and
# the controlled failure stay at the terminal.
#
#   scripts/dev-ui.sh            start both
#   scripts/dev-ui.sh --api      start only the adapter
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

API_PORT="${TRACECASE_API_PORT:-8787}"
PIDS=()

cleanup() {
  for pid in "${PIDS[@]:-}"; do
    kill "$pid" 2>/dev/null || true
  done
}
trap cleanup EXIT INT TERM

echo "starting the read-only adapter on 127.0.0.1:${API_PORT}"
python3 -m api.server --port "$API_PORT" &
PIDS+=($!)

if [ "${1:-}" = "--api" ]; then
  wait
  exit 0
fi

if [ ! -d web/node_modules ]; then
  echo
  echo "web/node_modules is missing. Install it once (this needs network):"
  echo "  npm --prefix web install"
  echo
  echo "The adapter is running; the console is not."
  wait
  exit 0
fi

echo "starting the console on http://localhost:5173"
TRACECASE_API="http://127.0.0.1:${API_PORT}" npm --prefix web run dev &
PIDS+=($!)

wait
