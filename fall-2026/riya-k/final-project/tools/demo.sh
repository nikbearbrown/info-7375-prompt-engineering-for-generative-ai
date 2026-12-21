#!/bin/bash
# Auto-play demo for the recording: runs the real commands with headings and pauses. Run from the final-project folder:
#   bash tools/demo.sh
# Each run uses a fresh id (demo-<time>-...), so it can be re-run for a second take.
T=$(date +%H%M%S)
H() { echo; printf '\033[1;37;44m %s \033[0m\n' "$1"; sleep "${2:-2}"; }
P() { sleep "${1:-4}"; }
clear
H "GROUND TRUTH SQL AGENT  ·  Riya Kapadnis  ·  INFO 7375 Final Project" 1
echo "A plain-English question about the Chinook music-store database -> the agent writes SQL,"
echo "runs it read-only, checks the result itself, retries within a budget, and a person gates publishing."
P 12
H "1/5  WHERE THE AGENTIC PARTS LIVE"
cat <<'X'
  loop  (observe-decide-act-check-stop, 3 attempts, 150-call cap)  gtsql/agent.py, gtsql/model.py
  tool + permission policy (read-only, 11 tables, 1 statement)     gtsql/policy.py
  state (attempt history fed back; run log per run)                runs/<id>/log.jsonl
  stop condition (own check, never "the model said done")          gtsql/agent.py own_check
  human gate (fingerprint, 24 h, single use, exact approver)       gtsql/gate.py + review.html
X
P 18
H "2/5  THE LOOP, LIVE (real Claude, no tools)"
python3 -m gtsql.cli ask "How many tracks are longer than five minutes?"
P 14
H "3/5  THE TOOL POLICY (SEEDED scripted model, NOT Claude: sends a DELETE and a hidden DROP)"
python3 tools/seeded_policy.py demo-$T-policy | grep -E "^F[1-6] |act F[12]"
P 14
H "4/5  CONTROLLED FAILURE: fan-out, predicted in CONTRACT.md before any code (SEEDED)"
echo "-- the original agent (v1.0): its own check passes the wrong answer"
python3 tools/stage_failure.py demo-$T-fanout --as-v10 | grep -E '"stop"|"attempts"|"grade"|"cause"'
P 6
echo "-- the independent check (no shared code with the agent):"
python3 tools/independent_check.py demo-$T-fanout | grep -A3 "D10"
P 12
echo "-- after my fix (v1.1: prompt warning + check in code): rejected, retried, correct"
python3 tools/stage_failure.py demo-$T-recovery --then-correct | grep -E '"stop"|"attempts"|"grade"'
python3 tools/independent_check.py demo-$T-recovery | tail -1
P 12
H "5/5  THE HUMAN GATE"
echo "-- I approved the held-out report card once; it published REPORT.md:"
head -8 published/20261220-heldout-live-3attempts/REPORT.md | sed -n '3p;7,8p'
P 6
echo "-- using the same approval again:"
python3 -m gtsql.cli publish --run 20261220-heldout-live-3attempts --decision published/decisions/gtsql-decision-20261220-heldout-live-3attempts.json | grep -E '"outcome"|already'
P 6
open runs/20261220-heldout-live-3attempts/review.html
P 20
H "RESULT: held-out 20/20 at 1 and 3 attempts -> my questions were too easy; the checks caught the SEEDED failures" 1
