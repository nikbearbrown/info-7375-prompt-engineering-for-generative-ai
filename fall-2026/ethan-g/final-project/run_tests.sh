#!/usr/bin/env bash
# DataSentry's tests: the contract's rules, the tools' permission policy, the loop, the gate, the scorer, the
# held-out guards, version 2's rules, and the must-never list (CONTRACT.md section 15, every line mapped to a test).
#
#   ./run_tests.sh                # every test (about a minute)
#   ./run_tests.sh -k gate        # only tests whose names contain "gate"
#
# No model calls and no network. A few tests read the data: run .venv/bin/python setup_data.py first, or they skip.
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "no .venv yet: python3.11 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt" >&2
  exit 1
fi
exec .venv/bin/python -m unittest discover -s tests "$@"
