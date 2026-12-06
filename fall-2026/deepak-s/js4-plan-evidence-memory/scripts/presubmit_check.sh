#!/usr/bin/env bash
# Pre-submit check for JS4, written by Claude Code (claude-opus-5-5), 2026-12-06. It replaces the
# JS3 script imported from 25da6f5, whose checks named JS3 files. Run it from inside
# js4-plan-evidence-memory/ in a git clone with history (the zip has no .git, so it cannot run there):
#   bash scripts/presubmit_check.sh
# Exits non-zero if any check fails, and prints READY when all pass.
set -uo pipefail

PY="${PYTHON:-.venv/bin/python}"
[ -x "$PY" ] || PY="python3"
fail=0
bad()  { echo "FAIL  $*"; fail=1; }
good() { echo "ok    $*"; }
MARK='TODO''(Deepak)'   # built in two parts so this file does not contain the marker

git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "FAIL  not inside a git repo (presubmit needs a git clone)"; exit 1; }
PREFIX="$(git rev-parse --show-prefix)"; PREFIX="${PREFIX%/}"
[ -n "$PREFIX" ] || { echo "FAIL  run this from the assignment folder, not the repo root"; exit 1; }
TRACKED="$(git ls-files .)"
# Posting text and fetched bodies (employers' own words): scanned for credentials only, not for emails.
RAW='^(runs/[^/]+/raw/.*|runs/[^/]+/js4/(claims\.jsonl|checks\.json|recount_.*\.json)|evidence/manual-capture/[^/]+/[^/]+\.body|evidence/manual/[^/]+\.raw|data/postings-[^/]+\.jsonl|state/seen\.json|evidence/memory/seen-v[0-9]+\.json|notes/notes\.json)$'
first_commit() { git log --diff-filter=A --format='%H %ct' --reverse -- "$@" | head -1; }

# 1. Required files
for f in README.md PLAN.md CAPTURE.md EVIDENCE.md MEMORY.md WORKERS.md SOURCES.md SIGNOFF.md FRICTIONAL.md \
         requirements.txt config/boards.json config/budgets.json config/js4_budgets.json state/seen.json \
         notes/notes.json evidence/memory/seen-v1.json evidence/memory/seen-v2.json jobwatch/js4cas.py \
         jobwatch/js4steps.py jobwatch/js4cli.py scripts/plan_check.py tests/js4/test_js4_injection.py; do
  echo "$TRACKED" | grep -qx "$f" && good "tracked: $f" || bad "missing or untracked: $f"
done

# 2. PLAN.md reviewed and committed before the first JS4 agent run (the first commit adding state/seen.json)
plan="$(git log --format='%H %ct' --grep='^js4: PLAN.md reviewed, before the first run' -- PLAN.md | tail -1)"
state="$(first_commit state/seen.json)"
if [ -z "$plan" ] || [ -z "$state" ]; then bad "no 'js4: PLAN.md reviewed, before the first run' commit, or no state/seen.json commit"
elif git merge-base --is-ancestor "${plan%% *}" "${state%% *}" && [ "${plan%% *}" != "${state%% *}" ]; then
  good "PLAN.md reviewed commit ${plan:0:7} precedes the first run commit ${state:0:7}"
else bad "the reviewed PLAN.md commit does not precede the first run"; fi
first_new_run="$(git log --diff-filter=A --format='%H' --reverse -- 'runs/2026120*' | head -1)"
if [ -n "$first_new_run" ] && git merge-base --is-ancestor "${plan%% *}" "$first_new_run"; then good "the day-2 run was committed after the plan"
else bad "no day-2 run, or it does not come after the plan"; fi

# 3. The review is saved, and the plan is acyclic and executable
for r in round1 round2; do
  for f in prompt.txt response.json response.txt; do
    echo "$TRACKED" | grep -qx "evidence/plan-review/$r/$f" && good "review saved: $r/$f" || bad "review missing: $r/$f"
  done
done
if python3 scripts/plan_check.py PLAN.md >/tmp/js4_plan_check.txt 2>&1; then good "plan_check: $(tail -1 /tmp/js4_plan_check.txt)"
else bad "plan_check failed: $(tail -1 /tmp/js4_plan_check.txt)"; fi

if python3 scripts/edge_check.py runs/20261206T190004Z >/tmp/js4_edge_check.txt 2>&1; then good "edge_check: $(tail -1 /tmp/js4_edge_check.txt)"
else bad "edge_check failed: $(tail -1 /tmp/js4_edge_check.txt)"; fi

# 4. At least three checks ran on real data, and one caught a planted error
"$PY" - <<'EOF' && good "checks: >= 3 check types ran on a live run; a SEEDED planted summary failed the recount" || bad "check evidence missing"
import glob, json, sys
live = [p for p in glob.glob("runs/*/js4/checks.json") if json.load(open(p.replace("js4/checks.json", "summary.json")))["label"] == "live"]
kinds = set()
for p in live:
    kinds |= {r["check"] for r in json.load(open(p))["results"]}
planted = [p for p in glob.glob("runs/*/js4/recount_SEEDED_*.json") if json.load(open(p))["recount"]["ok"] is False]
sys.exit(0 if len(kinds) >= 3 and planted and glob.glob("fixtures/seeded/SEEDED_summary_planted_wrong.json") else 1)
EOF

# 5. Memory: versions, the stale-write rejection, the two-day diff, fresh is not true
"$PY" - <<'EOF' && good "memory: v1 and v2 snapshots, state >= v2, stale write rejected, two-day diff, fresh-is-not-true" || bad "memory evidence missing or wrong"
import glob, json, sys
v = lambda p: json.load(open(p))["version"]
ok = v("evidence/memory/seen-v1.json") == 1 and v("evidence/memory/seen-v2.json") == 2 and v("state/seen.json") >= 2
ok &= any(json.load(open(p))["result"] == "rejected_stale" for p in glob.glob("runs/*/js4/state_write_stale_demo.json"))
ok &= "rejected_stale" in open("evidence/memory/stale_write_demo.txt").read()
ok &= bool(glob.glob("runs/*/js4/diff.json")) and "Two-day diff" in open("evidence/memory/two_day_diff.txt").read()
txt = open("evidence/memory/fresh_is_not_true.txt").read()
ok &= "disagreeing: 0" in txt and "cases: 0;" not in txt
sys.exit(0 if ok else 1)
EOF

# 6. The premortem was committed before the failure was triggered
pm="$(first_commit evidence/workers/premortem.md)"; wk="$(first_commit 'runs/*/js4/workers.json')"
if [ -n "$pm" ] && [ -n "$wk" ] && git merge-base --is-ancestor "${pm%% *}" "${wk%% *}" && [ "${pm%% *}" != "${wk%% *}" ]; then
  good "premortem ${pm:0:7} committed before the triggered failure ${wk:0:7}"
else bad "premortem not committed before workers.json"; fi
grep -q "rejected_stale" evidence/workers/race_triggered.txt && good "the triggered race shows a rejected stale write" || bad "race evidence missing"

# 7. No Deepak markers in delivered files (CLAUDE.md states the rule, so it is excluded)
hits="$(echo "$TRACKED" | grep -v -x 'CLAUDE.md' | xargs grep -n -I -F "$MARK" 2>/dev/null)"
[ -z "$hits" ] && good "no $MARK markers" || { bad "$MARK markers remain:"; echo "$hits" | head -20; }

# 8. Exact allow-list email check over non-raw files (each entry file:match; "@" split so this file never matches)
ALLOW=(
  "tests/js2/checks.py:boards-api.greenhouse.io""@""evil.com"   # JS2 check_B03, a URL with userinfo
)
hits="$(echo "$TRACKED" | grep -v -E "$RAW" | xargs grep -H -n -o -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' 2>/dev/null \
  | grep -v -i '@example\.com' | ALLOW_LIST="$(printf '%s\n' "${ALLOW[@]}")" awk -F: \
    'BEGIN{n=split(ENVIRON["ALLOW_LIST"],a,"\n"); for(i=1;i<=n;i++) ok[a[i]]=1} { if (!(($1 ":" $3) in ok)) print }')"
[ -z "$hits" ] && good "every email-like string outside raw files is @example.com or allow-listed" || { bad "emails to check:"; echo "$hits" | head -20; }

# 9. No caches or credentials tracked
hits="$(echo "$TRACKED" | grep -E '(^|/)(\.env[^/]*|\.venv|venv|__pycache__|\.pytest_cache|\.mypy_cache|\.ruff_cache|private|node_modules)(/|$)|\.key$|\.zip$|\.pyc$|\.lock$|\.egg-info(/|$)')"
[ -z "$hits" ] && good "no caches, credentials, private files, lock files or zips tracked" || { bad "should not be tracked:"; echo "$hits"; }
hits="$(echo "$TRACKED" | xargs grep -n -I -E 'sk-ant-[A-Za-z0-9_-]{10,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----' 2>/dev/null)"
[ -z "$hits" ] && good "no credential patterns" || { bad "possible credentials:"; echo "$hits" | head -20; }

# 10. Tree clean
st="$(git status --porcelain -- .)"
[ -z "$st" ] && good "working tree clean" || { bad "uncommitted changes:"; echo "$st" | head -20; }

# 11. Full test suite
if "$PY" -m pytest -q -p no:cacheprovider >/tmp/js4_presubmit_pytest.txt 2>&1; then good "pytest: $(tail -1 /tmp/js4_presubmit_pytest.txt)"
else bad "pytest failed: $(tail -1 /tmp/js4_presubmit_pytest.txt)"; fi

[ "$fail" -eq 0 ] && echo "PRESUBMIT: READY" || echo "PRESUBMIT: NOT READY"
exit "$fail"
