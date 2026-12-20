#!/bin/bash
# Held-out attempt 2. The seven scenarios, all four arms, one time.
#
# Authorised by Ashwin on 2026-12-19 after attempt 1 was lost to system sleep
# (eval/HELD-OUT-ATTEMPT-1.md: the lid was closed on battery and the Mac spent
# 93% of the run asleep). The authorisation is for ONE complete rerun:
#
#   "No selective retries, no tuning and no third attempt regardless of the
#    outcome."
#
# So this script has no arm selector and no retry. Whatever it produces is the
# held-out result.
#
# Every model parameter, budget, prompt and policy is identical to attempt 1,
# which was identical to the development runs. Nothing is tuned. The only
# changes are to where output goes and to what is checked before starting.
#
# Writes, none of which attempt 1 occupies:
#   results/heldout-2/              experiment A baseline
#   results/heldout-2-B/            experiment B baseline
#   evidence/subsets/heldout-2-B/   the MS-1 bytes BOTH B arms read
#   evidence/runs/held2-*-a1/       experiment A agent
#   evidence/runs/held2-*-b1/       experiment B agent
#   evidence/model-calls/heldout-2-*/
#   evidence/heldout-run-2.log      (the caller redirects into this)
#   evidence/heldout-attempt-2-pmset.txt
#   results/heldout-2-sleep-audit.json
#
# Usage:  ./scripts/run_heldout_2.sh
set -u
cd "$(dirname "$0")/.." || exit 9

fail() { echo; echo "REFUSED: $*"; exit 9; }

echo "########## held-out attempt 2 ##########"
date

# ---- gate 1: the freeze has not moved -------------------------------------
python3 scripts/verify_freeze.py >/dev/null 2>&1 \
  || fail "the frozen files do not hash to what they did at freeze-1-2026-12-18.
  Run scripts/verify_freeze.py and read the list. Do NOT re-stamp."
echo "gate 1 ok: freeze-1-2026-12-18 verified"

# ---- gate 2: attempt 1 is intact ------------------------------------------
python3 scripts/heldout_inventory.py >/dev/null 2>&1 \
  || fail "attempt 1 is not intact. Run scripts/heldout_inventory.py and read
  the list before anything else. Recover the files; do not re-take the
  inventory."
echo "gate 2 ok: all 74 attempt-1 files unchanged"

# ---- gate 3: the machine will stay awake ----------------------------------
python3 scripts/heldout_preflight.py || fail "preflight failed -- see above.
  Attempt 1 was lost by starting anyway and hoping."
echo "gate 3 ok: preflight passed"

# ---- gate 4: nothing of attempt 2's already exists ------------------------
for path in results/heldout-2 results/heldout-2-B evidence/subsets/heldout-2-B; do
  [ -e "$path" ] && fail "$path already exists. Attempt 2 has already run, and
  there is no third attempt. Nothing has been touched."
done
compgen -G "evidence/runs/held2-*" >/dev/null && fail "evidence/runs/held2-* already
  exists. Attempt 2 has already run, and there is no third attempt."
echo "gate 4 ok: no attempt-2 output exists yet"

# Marker for the sleep audit afterwards: anything pmset reports from here on
# is inside the run.
STARTED_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)
echo "started_at $STARTED_AT"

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

# -d display, -i idle, -m disk, -s system, -u user-active. Held for the WHOLE
# script rather than per invocation, which is the other thing attempt 1 got
# wrong. None of these can override clamshell sleep -- that is why gate 3
# checks the lid and the power instead of trusting this.
caffeinate -d -i -m -s -u -w $$ &
CAFFEINATE_PID=$!
trap 'kill $CAFFEINATE_PID 2>/dev/null' EXIT

log() { printf '\n=== %s\n' "$*"; }

# Between scenarios, not during: a loud warning costs nothing and a silent
# three-hour loss costs everything.
awake_check() {
  if ! pmset -g batt | grep -q "AC Power"; then
    echo "  !! WARNING: now on BATTERY. Plug in. Sleep will corrupt this run."
  fi
  if ioreg -r -k AppleClamshellState -d 4 2>/dev/null | grep -q '"AppleClamshellState" = Yes'; then
    echo "  !! WARNING: the LID IS CLOSED. Open it. This is what killed attempt 1."
  fi
}

MISSING=0

# ---------------------------------------------------------------- arm 1 of 4
log "A / agent     (full bundle, the development defaults)"
for s in $HELD; do
  awake_check
  python3 -m agent run \
    --run-dir "faults/scenarios/$s" \
    --scenario-id "$s" \
    --run-id "held2-$s-a1" \
    --adapter ollama --strict \
    --step-budget 8 --time-budget 900 --per-call-timeout 240 --quiet
  echo "  A agent $s exit=$?"
done

# ---------------------------------------------------------------- arm 2 of 4
log "A / baseline  (full bundle, num_ctx ${A_CTX})"
mkdir -p results/heldout-2 evidence/model-calls
for s in $HELD; do
  awake_check
  python3 -m eval.baseline \
    --bundle "faults/scenarios/$s" --scenario-id "$s" \
    --adapter ollama --strict --experiment A \
    --context-length "$A_CTX" \
    --run-id "$s-baseline" \
    --out-dir results/heldout-2 \
    --call-log-dir evidence/model-calls/heldout-2-A \
    --no-warm-up --quiet
  echo "  A baseline $s exit=$?"
done

# ---------------------------------------------------------------- arm 3 of 4
# --write-subset takes the PARENT directory: eval/baseline.py appends the
# scenario id itself.
log "B / baseline  (MS-1 subset, num_ctx ${B_CTX}) -- also writes the subsets"
mkdir -p results/heldout-2-B evidence/subsets/heldout-2-B
for s in $HELD; do
  awake_check
  python3 -m eval.baseline \
    --bundle "faults/scenarios/$s" --scenario-id "$s" \
    --adapter ollama --strict --experiment B \
    --context-length "$B_CTX" \
    --write-subset "evidence/subsets/heldout-2-B" \
    --run-id "$s-baseline-b" \
    --out-dir results/heldout-2-B \
    --call-log-dir evidence/model-calls/heldout-2-B \
    --no-warm-up --quiet
  echo "  B baseline $s exit=$?"
done

# ---------------------------------------------------------------- arm 4 of 4
log "B / agent     (the SAME subset bytes, num_ctx ${B_CTX})"
for s in $HELD; do
  awake_check
  if [ ! -d "evidence/subsets/heldout-2-B/$s/logs" ]; then
    echo "  B agent $s MISSING SUBSET -- experiment B is incomplete for this scenario"
    MISSING=$((MISSING + 1))
    continue
  fi
  TRACECASE_OLLAMA_NUM_CTX="$B_CTX" python3 -m agent run \
    --run-dir "evidence/subsets/heldout-2-B/$s" \
    --scenario-id "$s" \
    --adapter ollama --strict \
    --run-id "held2-$s-b1" \
    --per-call-timeout "$PER_CALL" \
    --time-budget "$TIME_BUDGET" \
    --quiet
  echo "  B agent $s exit=$?"
done

# ---- after: did the machine stay awake, and is attempt 1 still there? -----
log "post-run checks"
pmset -g log > evidence/heldout-attempt-2-pmset.txt 2>/dev/null
echo "saved evidence/heldout-attempt-2-pmset.txt"

python3 scripts/sleep_audit.py 'evidence/runs/held2-*-a1' \
  --pmset evidence/heldout-attempt-2-pmset.txt \
  --json results/heldout-2-sleep-audit.json
SLEPT=$?

python3 scripts/heldout_inventory.py
INTACT=$?

log "summary"
echo "  attempt 1 intact : $([ $INTACT -eq 0 ] && echo yes || echo 'NO -- INVESTIGATE')"
echo "  stayed awake     : $([ $SLEPT -eq 0 ] && echo yes || echo 'NO -- the run is contaminated')"
echo "  missing subsets  : $MISSING"
echo
echo "There is no third attempt. Whatever is above is the held-out result,"
echo "and it is reported as it stands."
date
[ "$MISSING" -gt 0 ] && exit 1
[ $SLEPT -ne 0 ] && exit 1
[ $INTACT -ne 0 ] && exit 1
log "ALL HELD-OUT ARMS DONE"
exit 0
