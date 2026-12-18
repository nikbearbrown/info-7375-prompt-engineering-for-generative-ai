#!/usr/bin/env bash
# DayThread: one command from a fresh clone. Creates .venv if missing, installs the pinned
# requirements, then serves the API and the built dashboard on http://127.0.0.1:8765 (local only).
# Needs Python 3.12 (uv is used if installed). Node is NOT needed: web/dist is committed.
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  if command -v uv >/dev/null 2>&1; then
    uv venv --python 3.12 .venv
    uv pip install --python .venv/bin/python -r requirements.txt
  else
    python3.12 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
  fi
fi
echo "DayThread: http://127.0.0.1:${DAYTHREAD_PORT:-8765}  (Ctrl-C to stop)"
exec .venv/bin/python -m server
