#!/bin/bash
# The seven held-out scenarios, all four arms, exactly as the eleven
# development scenarios were run.
#
# Ashwin authorised this on 2026-12-18, after freeze-1-2026-12-18, with four
# conditions written into the authorisation:
#
#   1. preserve every outcome, including failures
#   2. do not tune against held-out results
#   3. do not selectively re-run poor results
#   4. keep development and held-out results separate
#
# Condition 3 is why this script has no per-arm selector, unlike
# run_dev_arms.sh. There it was a kindness: an arm that completed cleanly
# should not be thrown away to redo one that did not. Here the same
# convenience is exactly the thing that is forbidden, so it is not offered.
# If this script has to be run again, it is run whole, and both sets of
# outputs are kept.
#
# Every parameter below is copied from the development runs. Nothing is
# chosen for the held-out set. The system itself is frozen and verifiable:
#   python3 scripts/verify_freeze.py
#
# Writes, all of them new paths that no development output occupies:
#   results/heldout/               experiment A baseline
#   results/heldout-B/             experiment B baseline
#   evidence/subsets/heldout-B/    the MS-1 bytes BOTH B arms read
#   evidence/runs/held-*-a1/       experiment A agent
#   evidence/runs/held-*-b1/       experiment B agent
#   evidence/model-calls/heldout-*/
#
# Usage:  ./scripts/run_heldout.sh
set -u
cd "$(dirname "$0")/.." || exit 9

if ! python3 scripts/verify_freeze.py >/dev/null 2>&1; then
  echo "REFUSED: the frozen files do not hash to what they did at the freeze."
  echo "Run scripts/verify_freeze.py and read the list before doing anything."
  exit 9
fi
echo "freeze verified: freeze-1-2026-12-18"

HELD=$(python3 -c "
import json
print(' '.join(s['scenario_id'] for s in json.load(open('faults/catalogue.json'))
                if s.get('split') == 'held-out'))
")
echo "scenarios: $HELD"

A_CTX=8192
B_CTX=32768
PER_CALL=600
TIME_BUDGET=900
export TRACECASE_OLLAMA_TIMEOUT_S="$PER_CALL"

log() { printf '\n=== %s\n' "$*"; }
MISSING=0

# ---------------------------------------------------------------- arm 1 of 4
log "A / agent     (full bundle, the development defaults)"
for s in $HELD; do
  caffeinate -i -s python3 -m agent run \
    --run-dir "faults/scenarios/$s" \
    --scenario-id "$s" \
    --run-id "held-$s-a1" \
    --adapter ollama --strict \
    --step-budget 8 --time-budget 900 --per-call-timeout 240 --quiet
  echo "  A agent $s exit=$?"
done

# ---------------------------------------------------------------- arm 2 of 4
log "A / baseline  (full bundle, num_ctx ${A_CTX})"
mkdir -p results/heldout evidence/model-calls
for s in $HELD; do
  caffeinate -i -s python3 -m eval.baseline \
    --bundle "faults/scenarios/$s" --scenario-id "$s" \
    --adapter ollama --strict --experiment A \
    --context-length "$A_CTX" \
    --run-id "$s-baseline" \
    --out-dir results/heldout \
    --call-log-dir evidence/model-calls/heldout-A \
    --no-warm-up --quiet
  echo "  A baseline $s exit=$?"
done

# ---------------------------------------------------------------- arm 3 of 4
# --write-subset takes the PARENT directory: eval/baseline.py appends the
# scenario id itself.
log "B / baseline  (MS-1 subset, num_ctx ${B_CTX}) -- also writes the subsets"
mkdir -p results/heldout-B evidence/subsets/heldout-B
for s in $HELD; do
  caffeinate -i -s python3 -m eval.baseline \
    --bundle "faults/scenarios/$s" --scenario-id "$s" \
    --adapter ollama --strict --experiment B \
    --context-length "$B_CTX" \
    --write-subset "evidence/subsets/heldout-B" \
    --run-id "$s-baseline-b" \
    --out-dir results/heldout-B \
    --call-log-dir evidence/model-calls/heldout-B \
    --no-warm-up --quiet
  echo "  B baseline $s exit=$?"
done

# ---------------------------------------------------------------- arm 4 of 4
log "B / agent     (the SAME subset bytes, num_ctx ${B_CTX})"
for s in $HELD; do
  if [ ! -d "evidence/subsets/heldout-B/$s/logs" ]; then
    echo "  B agent $s MISSING SUBSET -- experiment B is incomplete for this scenario"
    MISSING=$((MISSING + 1))
    continue
  fi
  TRACECASE_OLLAMA_NUM_CTX="$B_CTX" caffeinate -i -s python3 -m agent run \
    --run-dir "evidence/subsets/heldout-B/$s" \
    --scenario-id "$s" \
    --adapter ollama --strict \
    --run-id "held-$s-b1" \
    --per-call-timeout "$PER_CALL" \
    --time-budget "$TIME_BUDGET" \
    --quiet
  echo "  B agent $s exit=$?"
done

if [ "$MISSING" -gt 0 ]; then
  log "INCOMPLETE: $MISSING scenario(s) have no experiment-B subset"
  log "the B arms do not cover the same scenarios; do not report them as matched"
  echo "ALL HELD-OUT ARMS ATTEMPTED (with $MISSING missing subsets)"
  exit 1
fi
log "ALL HELD-OUT ARMS DONE"
