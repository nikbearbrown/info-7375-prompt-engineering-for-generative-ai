#!/bin/bash
# The P-1 vs P-2 comparison, on the 11 selected development scenarios.
#
# ONE VARIABLE: the worked example in the prompt. Everything else is copied
# from the run-config of the P-1 runs already on disk (dev-<scenario>-a1), and
# the values below are not to be "improved" while this is the live comparison:
#
#   num_ctx 8192 · num_predict 1024 · temperature 0 · seed 0
#   step budget 8 · time budget 900s · per-call 240s
#   min evidence 2 -- the default, and there is no flag for it; if that
#   default ever changes this comparison stops being matched
#   experiment A, the full scenario bundle, exactly as the a1 runs read it
#
# The per-call deadline is 240s and NOT the 600s used for experiment B. 600
# would be kinder, and it would also mean a P-2 run surviving a slow call that
# its P-1 counterpart was killed by -- a difference in the result produced by
# a difference in the method. If a P-2 run dies on the deadline, that is
# reported as a timeout, not quietly fixed.
#
# Writes evidence/runs/dev-<scenario>-p2/. Touches nothing else.
set -u
cd "$(dirname "$0")/.." || exit 9

DEV="bad-config-deploy-01 bad-config-deploy-02 dependency-timeout-01
     exhausted-connection-pool-01 exhausted-connection-pool-02 gc-pause-01
     queue-backlog-01 queue-backlog-03 slow-query-01 stale-cache-01
     stale-cache-02"

export TRACECASE_OLLAMA_NUM_CTX=8192
export TRACECASE_OLLAMA_TIMEOUT_S=240

printf '\n=== P-2 / agent  (experiment A settings, num_ctx 8192, per-call 240s)\n'
for s in $DEV; do
  python3 -m agent run \
    --run-dir "faults/scenarios/$s" \
    --scenario-id "$s" \
    --adapter ollama --strict \
    --prompt-version P-2 \
    --run-id "dev-$s-p2" \
    --step-budget 8 \
    --per-call-timeout 240 \
    --time-budget 900 \
    --quiet
  echo "  P-2 $s exit=$?"
done

printf '\n=== done. Compare with:\n'
printf '  python3 scripts/anchoring_counts.py --json evidence/context/anchoring-counts-p2.json\n'
