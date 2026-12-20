#!/bin/sh
# Run every development scenario once against the live model.
# Held-out scenarios are NOT touched: they wait for the freeze.
set -u
cd "$(dirname "$0")/.."
for id in $(python3 -c "
import json
print(' '.join(s['scenario_id'] for s in json.load(open('faults/catalogue.json')) if s.get('split')=='dev'))
"); do
  echo "=== $id ==="
  caffeinate -i -s python3 -m agent run \
    --run-dir "faults/scenarios/$id" \
    --scenario-id "$id" \
    --run-id "dev-$id-a1" \
    --adapter ollama --strict \
    --step-budget 8 --time-budget 900 --per-call-timeout 240 --quiet
  echo "exit=$?"
done
echo "ALL DEV SCENARIOS DONE"
