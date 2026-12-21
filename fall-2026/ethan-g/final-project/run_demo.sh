#!/usr/bin/env bash
# DataSentry without a Claude Code login: what the recorded runs show, reproduced from the records.
#
#   ./run_demo.sh
#
# Needs the data (.venv/bin/python setup_data.py). Makes no model call and writes nothing into the repository:
#   1. replays the approved version 2 run (2026-12-18_043719_yellow-v2-2) from its recorded tool calls, into a
#      temporary folder: the same loop, tools, planting and scoring, with the recorded replies in place of Claude;
#   2. checks that Ethan's approval of it still counts (gate --verify: nothing it is bound to has changed);
#   3. prints the recorded result on the unseen month, June 2026, scored once after that approval;
#   4. says how to make a live run and open the gate yourself (both need your own terminal and a Claude Code login).
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
RUN=runs/2026-12-18_043719_yellow-v2-2
[ -x "$PY" ] || { echo "no .venv yet: see README.md, Setup" >&2; exit 1; }
[ -f data/v2/clean.parquet ] || { echo "no data yet: run $PY setup_data.py first" >&2; exit 1; }
TMP="$(mktemp -d)"

echo "── 1. replaying $RUN (no model calls; recorded replies in place of Claude)"
$PY - "$RUN" "$TMP" <<'EOF'
import json, sys
from datasentry import replay
rec = json.load(open(sys.argv[1] + "/state.json"))
st = replay.replay(sys.argv[1], runs_dir=sys.argv[2])
same = st["rounds"][-1]["checks_sha256"] == rec["rounds"][-1]["checks_sha256"]
print(f"   development: {st['rounds'][-1]['caught']}; good rows flagged: {st['rounds'][-1]['clean_rows_flagged']}")
print(f"   yellow October (rebuilt), before the gate: {st['heldout_before_gate']}")
print(f"   the same checks as the recorded run: {'yes' if same else 'NO'} ({st['rounds'][-1]['checks_sha256'][:8]})")
EOF

echo
echo "── 2. does Ethan's approval of that run still count?"
$PY -m datasentry.gate --verify approved/2026-12-18_043719_yellow-v2-2/approval.json

echo
echo "── 3. June 2026, version 2's unseen month, scored once with the approved checks"
$PY - <<'EOF'
import json
r = json.load(open("approved/2026-12-18_043719_yellow-v2-2/heldout-yellow-2026-06-v2.json"))
print(f"   {r['caught']}/{r['total']} defect types caught; clean copy {'passes' if r['clean']['pass'] else 'FAILS'} "
      f"({r['clean']['flagged_rows']} good rows flagged); scored {r['scored']}")
print("   every run and decision: results/run-report.md")
EOF

echo
echo "── 4. yourself, in your own terminal, with a Claude Code login:"
echo "   $PY -m datasentry.run --label my-run                # a live run (about 3-5 minutes plus the stop-point pause; Enter skips it)"
echo "   $PY -m datasentry.gate runs/<the run's folder>      # the gate: approve, refuse or defer"
rm -rf "$TMP"
