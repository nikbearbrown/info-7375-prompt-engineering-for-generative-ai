#!/bin/bash
# Both development arms, for both experiments. Sequential on purpose: two runs
# sharing one 7B model on one laptop measure contention, not the arms.
#
#   Experiment A  full bundle, as much as fits.  num_ctx 8192, matching the
#                 agent runs already on disk (eval/RUN-MANIFEST.json).
#   Experiment B  matched evidence chosen by rule MS-1, BOTH arms pointed at
#                 the same bytes on disk.        num_ctx 32768, approved by
#                 Ashwin 2026-12-17 on the §4c retention measurements.
#
# Writes: results/baseline/        experiment A baseline
#         results/baseline-B/      experiment B baseline
#         evidence/subsets/B/      the MS-1 bytes BOTH B arms read
#         evidence/runs/dev-*-b1/  experiment B agent
#
# Nothing here touches an existing run folder, the gate log, or the frozen
# prompt. Re-running it overwrites only its own outputs.
#
# Usage:  ./scripts/run_dev_arms.sh [arm ...]      arms: A, Bbase, Bagent
#         ./scripts/run_dev_arms.sh                all three, in order
#
# The arms are selectable because they are not equally expensive to redo and
# an arm that completed cleanly should not be thrown away to re-run one that
# did not.
set -u
cd "$(dirname "$0")/.." || exit 9

WANT="${*:-A Bbase Bagent}"
wants() { case " $WANT " in *" $1 "*) return 0;; *) return 1;; esac; }

DEV="bad-config-deploy-01 bad-config-deploy-02 dependency-timeout-01
     exhausted-connection-pool-01 exhausted-connection-pool-02 gc-pause-01
     queue-backlog-01 queue-backlog-03 slow-query-01 stale-cache-01
     stale-cache-02"

A_CTX=8192
B_CTX=32768
# Raised from 240s because the num_ctx pilot showed a long tail that is a
# property of this machine, not of the model (SELECTION-RULE 4c). The overall
# investigation deadline is UNCHANGED at 900s, and the agent takes the smaller
# of the two, so a single slow call can no longer kill a run while the run as a
# whole is still bounded exactly as experiment A's runs were.
PER_CALL=600
TIME_BUDGET=900

# The SAME per-call deadline for every arm. The baseline CLI has no timeout
# flag of its own -- it used agent/model.py's 300s default, which was generous
# at num_ctx 8192 and was not at 32768. The B baseline arm lost
# bad-config-deploy-02 to it, and because that run is what WRITES the subset,
# the B agent arm would then have skipped the same scenario: two arms of a
# matched comparison covering different scenarios, which is no comparison at
# all. Exported, so both the baseline and the agent see one number.
export TRACECASE_OLLAMA_TIMEOUT_S="$PER_CALL"

log() { printf '\n=== %s\n' "$*"; }

# ---------------------------------------------------------------- arm 1 of 3
MISSING=0

if wants A; then
log "A / baseline  (full bundle, num_ctx ${A_CTX})"
mkdir -p results/baseline evidence/model-calls
for s in $DEV; do
  python3 -m eval.baseline \
    --bundle "faults/scenarios/$s" --scenario-id "$s" \
    --adapter ollama --strict --experiment A \
    --context-length "$A_CTX" \
    --run-id "$s-baseline" \
    --out-dir results/baseline \
    --call-log-dir evidence/model-calls/baseline-A \
    --no-warm-up --quiet
  echo "  A baseline $s exit=$?"
done
fi

# ---------------------------------------------------------------- arm 2 of 3
if wants Bbase; then
# --write-subset takes the PARENT directory: eval/baseline.py appends the
# scenario id itself (baseline.py, os.path.join(args.write_subset,
# scenario_id)). Passing ".../B/$s" writes ".../B/$s/$s" and the agent arm
# then finds nothing where it looks.
log "B / baseline  (MS-1 subset, num_ctx ${B_CTX}) -- also writes the subsets"
mkdir -p results/baseline-B evidence/subsets/B
for s in $DEV; do
  python3 -m eval.baseline \
    --bundle "faults/scenarios/$s" --scenario-id "$s" \
    --adapter ollama --strict --experiment B \
    --context-length "$B_CTX" \
    --write-subset "evidence/subsets/B" \
    --run-id "$s-baseline-b" \
    --out-dir results/baseline-B \
    --call-log-dir evidence/model-calls/baseline-B \
    --no-warm-up --quiet
  echo "  B baseline $s exit=$?"
done
fi

# ---------------------------------------------------------------- arm 3 of 3
if wants Bagent; then
log "B / agent     (the SAME subset bytes, num_ctx ${B_CTX})"
for s in $DEV; do
  if [ ! -d "evidence/subsets/B/$s/logs" ]; then
    # Loud, and counted. A skipped scenario here means the two B arms no
    # longer read the same bytes for the same scenarios, which is the one
    # thing experiment B exists to guarantee.
    echo "  B agent $s MISSING SUBSET -- experiment B is incomplete for this scenario"
    MISSING=$((MISSING + 1))
    continue
  fi
  TRACECASE_OLLAMA_NUM_CTX="$B_CTX" python3 -m agent run \
    --run-dir "evidence/subsets/B/$s" \
    --scenario-id "$s" \
    --adapter ollama --strict \
    --run-id "dev-$s-b1" \
    --per-call-timeout "$PER_CALL" \
    --time-budget "$TIME_BUDGET" \
    --quiet
  echo "  B agent $s exit=$?"
done
fi

if [ "$MISSING" -gt 0 ]; then
  log "INCOMPLETE: $MISSING scenario(s) have no experiment-B subset"
  log "the B arms do not cover the same scenarios; do not report them as matched"
  exit 1
fi
log "done"
