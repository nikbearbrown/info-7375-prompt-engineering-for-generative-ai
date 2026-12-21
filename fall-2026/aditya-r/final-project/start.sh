#!/usr/bin/env bash
# DayThread: one command from a fresh clone. Creates .venv if missing, installs the pinned
# requirements, then serves the API and the built dashboard on http://127.0.0.1:8765 (local only).
# Needs Python 3.12 (uv is used if installed). Node is NOT needed: web/dist is committed.
# Install the checker BEFORE starting (README, "Install and run"); otherwise use Reload checker.
set -euo pipefail
cd "$(dirname "$0")"
if [ -x .venv/bin/python ]; then
  echo "DayThread: reusing the existing .venv ($(.venv/bin/python --version 2>&1)); delete .venv to reinstall."
else
  if command -v uv >/dev/null 2>&1; then
    uv venv --python 3.12 .venv
    uv pip install --python .venv/bin/python -r requirements.txt
  elif command -v python3.12 >/dev/null 2>&1; then
    python3.12 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
  else
    echo "DayThread: Python 3.12 not found. Install uv ('brew install uv', then 'uv python install 3.12')," >&2
    echo "or Python 3.12 itself ('brew install python@3.12' or the python.org installer), then rerun." >&2
    exit 1
  fi
fi
CHECKER_DIR="${DAYTHREAD_CHECKER:-models/daythread-checker}"
if [ ! -f "$CHECKER_DIR/model.safetensors" ]; then
  echo "DayThread: no checker in $CHECKER_DIR. Checks will stay incomplete until you install"
  echo "  the model archive (README, 'The trained model', option A), then press Reload checker on the Overview page."
fi
echo "DayThread: http://127.0.0.1:${DAYTHREAD_PORT:-8765}  (Ctrl-C to stop)"
exec .venv/bin/python -m server
