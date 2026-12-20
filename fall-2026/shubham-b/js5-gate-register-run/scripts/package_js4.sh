#!/usr/bin/env bash
# Builds the JS4 course folder and the Canvas zip from the committed HEAD (nothing uncommitted).
# It refuses while a student placeholder, the unsigned sign-off, an unadopted PLAN.md or an
# unfilled day-2 marker remains. It does not commit, push or upload anything.
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"
course_repo="$repo/../info-7375-prompt-engineering-for-generative-ai"
folder="$course_repo/fall-2026/shubham-b/js4-plan-evidence-memory"
zip_path="$repo/../Bagwe_Shubham_INFO7375_JS4.zip"

cd "$repo"
if [[ -n "$(git status --porcelain)" ]]; then
  echo "refusing: commit or discard local changes first" >&2; exit 1
fi
# FOR_SHUBHAM.md and the unedited reviewer replies in docs/js4/review quote the markers.
if grep -q "Signed or withheld: ____" README.md \
  || grep -q "Status:\*\* Claude's draft, not yet" PLAN.md \
  || grep -rq --exclude=FOR_SHUBHAM.md --exclude-dir=review -e "\[Shubham" -e "\[Step 3" -e "\[day 2\]" -e "\[filled after" \
       README.md FRICTIONAL.md SOURCES.md PLAN.md docs/js4; then
  echo "refusing: a placeholder, the unsigned sign-off, an unadopted PLAN.md or a day-2 marker remains" >&2
  exit 1
fi

commit="$(git rev-parse HEAD)"
rm -rf "$folder"
mkdir -p "$folder"
# JS4 only: the code it runs on, its tests, its docs and data, and the five older saved lists it
# reads (the four S0 seed files and the 11-09 Stripe list recounted for C1). Older layers' docs,
# data and tests stay out; their tests need those layers' evidence.
git archive HEAD -- .gitignore .python-version pyproject.toml uv.lock \
  README.md PLAN.md SOURCES.md FRICTIONAL.md FILTER.md CONTRACT.md GATE.md \
  src config persona prompts scripts/package_js4.sh docs/js4 data/js4 \
  tests/__init__.py tests/conftest.py tests/fakes.py tests/pipeline_harness.py tests/js4 tests/fixtures/js4 \
  data/watch/boards/greenhouse-stripe/live/runs/2026-11-11T01-26-35Z/raw/greenhouse-stripe.json \
  data/watch/boards/greenhouse-figma/live/runs/2026-11-11T01-26-35Z/raw/greenhouse-figma.json \
  data/watch/boards/ashby-ramp/live/runs/2026-11-11T01-26-36Z/raw/ashby-ramp.json \
  data/watch/boards/ashby-linear/live/runs/2026-11-11T01-26-36Z/raw/ashby-linear.json \
  data/watch/boards/greenhouse-stripe/live/runs/2026-11-09T08-14-23Z/raw/greenhouse-stripe.json \
  | tar -x -C "$folder"
# Claude's checklist is draft material, not submission (JS2 TA note).
rm -f "$folder/docs/js4/FOR_SHUBHAM.md"
# Keep only the JS4 section of the three files that also log the earlier layers.
for f in README.md SOURCES.md FRICTIONAL.md; do
  python3 - "$folder/$f" <<'PY'
import re, sys
p = sys.argv[1]
t = open(p, encoding="utf-8").read()
head, sep, _ = t.partition("\n## Job-Search Agent 3")
assert sep, f"{p}: no JS3 heading to cut at"
open(p, "w", encoding="utf-8").write(re.sub(r"(\s|-)*$", "", head) + "\n")
PY
done
rm -f "$zip_path"
(cd "$folder/.." && zip -qr "$zip_path" "$(basename "$folder")")

echo "folder: $folder"
echo "zip:    $zip_path"
echo "commit: $commit"
echo "Next, by hand: cd \"$course_repo\" && git add fall-2026/shubham-b/js4-plan-evidence-memory && git commit && git push"
