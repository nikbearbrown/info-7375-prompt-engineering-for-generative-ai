#!/bin/bash
# End-to-end check on a FRESH COPY of this folder (the real folder is never written).
#   bash evidence/test-runs/END-TO-END.sh            # offline steps + a live day without Claude
#   bash evidence/test-runs/END-TO-END.sh --claude   # the live day also calls Claude (about 10 calls, ~$0.25)
#   bash evidence/test-runs/END-TO-END.sh --fast     # skip the mutants (~10 min)
# Output: one PASS/FAIL line per step; a log is saved next to this script.
set -u
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
STAMP=$(date -u +%Y-%m-%dT%H-%M-%SZ)
LOG="$HERE/evidence/test-runs/$STAMP-END-TO-END-fresh-copy.txt"
CLAUDE=0; FAST=0
for a in "$@"; do [ "$a" = "--claude" ] && CLAUDE=1; [ "$a" = "--fast" ] && FAST=1; done
WORK=$(mktemp -d -t js4e2e)
cp -R "$HERE"/. "$WORK"/ && rm -rf "$WORK"/evidence/test-runs/*.txt && find "$WORK" -name __pycache__ -prune -exec rm -rf {} +
cd "$WORK"
pass=0; fail=0
step() { # name, command...
  local name="$1"; shift
  local out; out=$("$@" 2>&1); local rc=$?
  if [ $rc -eq 0 ]; then echo "PASS  $name"; pass=$((pass+1)); else echo "FAIL  $name (exit $rc)"; fail=$((fail+1)); fi
  echo "$out" | tail -25 | sed 's/^/      /'
}
expect() { # name, expected-exit, command...
  local name="$1" want="$2"; shift 2
  local out; out=$("$@" 2>&1); local rc=$?
  if [ $rc -eq "$want" ]; then echo "PASS  $name (exit $rc as expected)"; pass=$((pass+1)); else echo "FAIL  $name (exit $rc, wanted $want)"; fail=$((fail+1)); fi
  echo "$out" | tail -12 | sed 's/^/      /'
}
{
echo "END-TO-END on a fresh copy · started $(date -u +%FT%TZ) · python $(python3 --version 2>&1) · claude=$CLAUDE fast=$FAST"
step "1 unit tests" python3 -m unittest discover -s tests -t .
[ $FAST -eq 0 ] && step "2 wrong versions (every mutant KILLED)" python3 tests/run_mutants.py
step "3 plan check: RUNNABLE" python3 -m js4.plan check
step "4 committed evidence re-checked offline" python3 -m js4.verify
step "5 recheck day 1 reproduces 7 changes under checks v5" bash -c 'python3 -m js4.recheck runs/*day1-seeded | grep -q "21 recomputed, 7 changed"'
step "5b blind hand-check cards build (24 cards, no verdict shown); report runs on a CONSTRUCTED answer sheet" bash -c '
  rm -rf runs/handcheck && python3 -m js4.handcheck cards | grep -q "^24 cards" &&
  ! grep -qiE "verified|contradicted|not_checkable" runs/handcheck/cards.md &&
  python3 -c "import csv;r=list(csv.DictReader(open(\"runs/handcheck/omkar-verdicts.csv\")));[x.update(omkar_verdict=\"cannot tell\",omkar_why=\"CONSTRUCTED e2e answer\") for x in r];w=csv.DictWriter(open(\"runs/handcheck/omkar-verdicts.csv\",\"w\",newline=\"\"),r[0].keys());w.writeheader();w.writerows(r)" &&
  python3 -m js4.handcheck report | grep -q "/24 agree"'
# 6-8: a new memory from scratch in the copy
rm -rf state runs/2026-* runs/premortem-*
expect "6 seeded day from scratch (INCOMPLETE: webflow empty)" 3 python3 -m js4.run --mode seeded --seed seed/2026-11-17T06-16-31Z --label e2e-seeded --no-claude
step "6b memory is v2 after a seeded day, one stale write rejected and rebased" bash -c 'python3 -m js4.memory show | head -1 | grep -q "^version 2" && python3 -m js4.memory log | grep -q rejected_stale'
if [ $CLAUDE -eq 1 ]; then LIVE=(python3 -m js4.run --mode live --label e2e-live); else LIVE=(python3 -m js4.run --mode live --label e2e-live --no-claude); fi
expect "7 LIVE day (network: 3 allow-listed hosts)" 3 "${LIVE[@]}"
step "7b live day wrote v4; some lookups 404 -> gone" bash -c 'python3 -m js4.memory show | head -1 | grep -q "^version 4" && grep -q "gone_confirmed | [1-9]" runs/*e2e-live/REPORT.md'
step "8 premortem P1-P4 (constructed transports, no Claude)" python3 -m js4.premortem --no-claude
step "8b premortem outcomes" python3 - <<'PY'
import json,glob
r=json.load(open(sorted(glob.glob("runs/premortem-*/results.json"))[-1]))
p1=r["P1"]; p2=r["P2"]; p3=r["P3"]; p4=r["P4"]
assert p1["naive"]["after_both"]["survived"]["G"]==0, "naive should lose G"
assert p1["cas"]["after_reconcile"]["survived"]=={"G":5,"AL":3}, p1["cas"]
assert p2["greenhouse:datadog"]["changed"]==0 and p2["greenhouse:toast"]["changed"]==0
assert p3["status"] in ("listed","live") and p3["memory_version"]==1 and not p3["any_gone_in_memory"]
assert p4["reject"]["reconcile"]["result"]=="needs_review" and not p4["plan_check_with_shared_board"]["plan_ok"]
print("P1 naive lost G; CAS kept both; P2 0 changes; P3 data only; P4 needs_review + plan refused")
PY
step "9 privacy: no home path, real e-mail or persona contact in the folder" bash -c '! grep -rIl -e "/Users/" -e "northeastern.edu" -e "aarav.patel@example.com" state runs *.md js4 2>/dev/null | grep -v "^js4/verify.py"'
echo "RESULT: $pass PASS, $fail FAIL · finished $(date -u +%FT%TZ)"
} 2>&1 | tee "$LOG"
rm -rf "$WORK"
