#!/usr/bin/env bash
# Pre-submit check for JS5, written by Claude Code (claude-opus-5-5), 2026-12-13. It replaces the
# JS4 script imported from 0791f57, whose checks named JS4 files. Run it from inside
# js5-gate-register-run/ in a git clone with history (the zip has no .git, so it cannot run there):
#   bash scripts/presubmit_check.sh
# Exits non-zero if any check fails, and prints READY when all pass.
set -uo pipefail

PY="${PYTHON:-.venv/bin/python}"
[ -x "$PY" ] || PY="python3"
fail=0
bad()  { echo "FAIL  $*"; fail=1; }
good() { echo "ok    $*"; }
MARK='TODO''(Deepak)'   # built in two parts so this file does not contain the marker
TMP="$(mktemp -d)"

git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "FAIL  not inside a git repo (presubmit needs a git clone)"; exit 1; }
PREFIX="$(git rev-parse --show-prefix)"; PREFIX="${PREFIX%/}"
[ -n "$PREFIX" ] || { echo "FAIL  run this from the assignment folder, not the repo root"; exit 1; }
TRACKED="$(git ls-files .)"
# Posting text and fetched bodies (employers' own words): scanned for credentials only, not for emails.
RAW='^(runs/[^/]+/raw/.*|runs/[^/]+/js4/(claims\.jsonl|checks\.json|recount_.*\.json)|evidence/manual-capture/[^/]+/[^/]+\.body|evidence/manual/[^/]+\.raw|data/postings-[^/]+\.jsonl|state/seen\.json|evidence/memory/seen-v[0-9]+\.json|notes/notes\.json|proposals/[^/]+/lookup-bodies/[^/]+\.body|evaluation/[^/]+/lookup-bodies/[^/]+\.body)$'
first_commit() { git log --diff-filter=A --format='%H %ct' --reverse -- "$@" | head -1; }
before() { # before A B: commit A is a strict ancestor of commit B
  [ -n "$1" ] && [ -n "$2" ] && [ "$1" != "$2" ] && git merge-base --is-ancestor "$1" "$2"; }

# 1. Required files
for f in README.md SOURCES.md APPROVAL.md REGISTER.md CONTROLLED_FAILURE.md REPORT.md CLAIMS.md SIGNOFF.md \
         FRICTIONAL.md GATE_API.md PLAN.md requirements.txt config/approvers.json config/boards.json \
         jobwatch/gate.py jobwatch/js5cli.py jobwatch/evaluation.py tests/js5/test_deepak_gate.py tests/js5/test_gate.py \
         approvals/approvals.json evalset/evalset.json proposals/20261213T205808Z-v1.json \
         evaluation/day3-real.json evidence/claims/graph.json evidence/mutants/mutation_check.txt \
         evidence/audit-review/prompt.md evidence/audit-review/response.json evidence/audit-review/response.md \
         evidence/clearances/gate_clearances.md packet/LINKS.md \
         packet/01-brief.md packet/02-data-boundary.md packet/03-action-surface-map.md packet/04-plan.md \
         packet/05-gates.md packet/06-premortem.md packet/07-evidence.md packet/08-artifact.md \
         packet/09-audit-note.md packet/10-transfer-reflection.md; do
  echo "$TRACKED" | grep -qx "$f" && good "tracked: $f" || bad "missing or untracked: $f"
done

# 2. The Phase 1 documents commit precedes the first gate-code commit; my test was committed before gate.py
docs="$(git log --format='%H' --grep='^js5: APPROVAL, REGISTER and the failure prediction before gate code' | tail -1)"
code="$(first_commit jobwatch/gate.py)"; code="${code%% *}"
mine="$(first_commit tests/js5/test_deepak_gate.py)"; mine="${mine%% *}"
before "$docs" "$code" && good "documents commit ${docs:0:7} precedes the first gate code ${code:0:7}" || bad "documents commit does not precede gate code"
before "$mine" "$code" && good "my gate test ${mine:0:7} was committed before gate.py" || bad "my gate test does not precede gate.py"
for f in APPROVAL.md REGISTER.md CONTROLLED_FAILURE.md; do
  git cat-file -e "$docs:$PREFIX/$f" 2>/dev/null && good "$f is in the documents commit" || bad "$f is not in the documents commit"
done

# 3. The failure prediction precedes the trigger
trig="$(first_commit evidence/phase3/controlled_failure_trigger.txt)"; trig="${trig%% *}"
git show "$docs:$PREFIX/CONTROLLED_FAILURE.md" 2>/dev/null | grep -q '^## Prediction' && before "$docs" "$trig" \
  && good "prediction ${docs:0:7} committed before the trigger ${trig:0:7}" || bad "prediction does not precede the trigger"

# 4. An approval record and the fingerprint refusal exist; the closure was refused
"$PY" - <<'EOF' && good "approval record by the named approver; SEEDED fingerprint change refused; SEEDED closure refused" || bad "approval or refusal evidence missing"
import json, sys
names = json.load(open("config/approvers.json"))["approvers"]
recs = json.load(open("approvals/approvals.json"))["records"]
ok = any(r.get("verdict") == "APPROVE" and r.get("approver") in names for r in recs)
g = json.load(open("proposals/SEEDED_changed_20261213T205808Z-v1/gate-old-approval.json"))
ok &= g["verdict"] == "REFUSE" and any("fingerprint mismatch" in x for x in g["reasons"])
c = json.load(open("proposals/20261213T205808Z-v1/gate-SEEDED-closure.json"))
ok &= c["verdict"] == "REFUSE" and any("closed after approval" in x for x in c["reasons"])
sys.exit(0 if ok else 1)
EOF

# 5. The skip rate is at least 50%, or the shortfall is stated
"$PY" - <<'EOF' && good "skip rate on the real evaluation set >= 0.5" || bad "skip rate below 0.5 and no shortfall stated"
import json, sys
d = json.load(open("evaluation/day3-real.json"))
rate = d["skipped"] / d["evaluated"]
sys.exit(0 if rate >= 0.5 or "shortfall" in open("REPORT.md").read() else 1)
EOF

# 6. The claim tool reports no UNSUPPORTED claim
if "$PY" -B scripts/claims_check.py REPORT.md --write >"$TMP/claims.txt" 2>&1 && grep -q ' 0 UNSUPPORTED' "$TMP/claims.txt"; then good "$(tail -1 "$TMP/claims.txt")"
else bad "claims_check: $(tail -1 "$TMP/claims.txt")"; fi

# 7. The link checker passes
if "$PY" -B scripts/link_check.py >"$TMP/links.txt" 2>&1; then good "$(tail -1 "$TMP/links.txt")"
else bad "link_check: $(tail -3 "$TMP/links.txt")"; fi

# 8. The audit predictions precede the review
pred="$(git log --format='%H' --grep='^js5: audit predictions committed before the review' | tail -1)"
rev="$(first_commit evidence/audit-review/response.json)"; rev="${rev%% *}"
before "$pred" "$rev" && good "audit predictions ${pred:0:7} committed before the review ${rev:0:7}" || bad "audit predictions do not precede the review"

# 9. The audit judgments, Gap Account, decision and sign-off are filled
"$PY" - <<'EOF' && good "audit judgments, Gap Account, decision, transfer, sign-off and every Frictional entry filled" || bad "a part of Deepak's is not filled"
import re, sys
note = open("packet/09-audit-note.md").read()
ten = open("packet/10-transfer-reflection.md").read()
so = open("SIGNOFF.md").read()
ok = "(added after the review" not in note and note.count("| genuine |") + note.count("| false positive |") >= 1
ok &= "## 4. Gap Account" in note and "(my words)" in note.split("## 4. Gap Account")[1]
ok &= bool(re.search(r"^## Decision: (ship|narrow|defer|stop)$", ten, re.M)) and ten.count("(my words") >= 4
ok &= "(asked at the end" not in so
for h in ["Checked", "How", "Cleared by", "Not checked", "Not claiming", "Signed or withheld"]:
    part = so.split(f"## {h}\n", 1)
    ok &= len(part) == 2 and part[1].split("\n## ", 1)[0].strip() != ""
fr = open("FRICTIONAL.md").read()
for ph in ["### Phase 0", "### Phase 1", "### Phase 2", "### Phases 3 to 6"]:
    ok &= ph in fr and "(my words)" in fr.split(ph, 1)[1].split("\n### ", 1)[0]
sys.exit(0 if ok else 1)
EOF

# 10. The email scan passes, and every email-like string outside raw files is @example.com or allow-listed
if "$PY" -B scripts/email_scan.py >"$TMP/email.txt" 2>&1; then good "$(tail -1 "$TMP/email.txt")"
else bad "email_scan: $(tail -3 "$TMP/email.txt")"; fi
ALLOW=(
  "tests/js2/checks.py:boards-api.greenhouse.io""@""evil.com"   # JS2 check_B03, a URL with userinfo
)
hits="$(echo "$TRACKED" | grep -v -E "$RAW" | xargs grep -H -n -o -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' 2>/dev/null \
  | grep -v -i '@example\.com' | ALLOW_LIST="$(printf '%s\n' "${ALLOW[@]}")" awk -F: \
    'BEGIN{n=split(ENVIRON["ALLOW_LIST"],a,"\n"); for(i=1;i<=n;i++) ok[a[i]]=1} { if (!(($1 ":" $3) in ok)) print }')"
[ -z "$hits" ] && good "every email-like string outside raw files is @example.com or allow-listed" || { bad "emails to check:"; echo "$hits" | head -20; }

# 11. No Deepak markers in delivered files (CLAUDE.md states the rule, so it is excluded)
hits="$(echo "$TRACKED" | grep -v -x 'CLAUDE.md' | xargs grep -n -I -F "$MARK" 2>/dev/null)"
[ -z "$hits" ] && good "no $MARK markers" || { bad "$MARK markers remain:"; echo "$hits" | head -20; }

# 12. No caches or credentials tracked
hits="$(echo "$TRACKED" | grep -E '(^|/)(\.env[^/]*|\.venv|venv|__pycache__|\.pytest_cache|\.mypy_cache|\.ruff_cache|private|node_modules)(/|$)|\.key$|\.zip$|\.pyc$|\.lock$|\.egg-info(/|$)')"
[ -z "$hits" ] && good "no caches, credentials, private files, lock files or zips tracked" || { bad "should not be tracked:"; echo "$hits"; }
hits="$(echo "$TRACKED" | xargs grep -n -I -E 'sk-ant-[A-Za-z0-9_-]{10,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----' 2>/dev/null)"
[ -z "$hits" ] && good "no credential patterns" || { bad "possible credentials:"; echo "$hits" | head -20; }

# 13. Tree clean (also catches a CLAIMS.md, graph or LINKS.md that steps 6 and 7 regenerated differently)
st="$(git status --porcelain -- .)"
[ -z "$st" ] && good "working tree clean" || { bad "uncommitted changes:"; echo "$st" | head -20; }

# 14. Full test suite
if "$PY" -B -m pytest -q -p no:cacheprovider >"$TMP/pytest.txt" 2>&1; then good "pytest: $(tail -1 "$TMP/pytest.txt")"
else bad "pytest failed: $(tail -1 "$TMP/pytest.txt")"; fi

rm -rf "$TMP"
[ "$fail" -eq 0 ] && echo "PRESUBMIT: READY" || echo "PRESUBMIT: NOT READY"
exit "$fail"
