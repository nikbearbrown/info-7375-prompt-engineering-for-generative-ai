#!/usr/bin/env bash
# Copies the committed JS5 files into the course folder and makes one local course-repo commit,
# so the course repo shows the order of the JS5 checkpoints. It never pushes.
# Usage: scripts/sync_js5.sh "checkpoint message"
set -euo pipefail

msg="${1:?usage: scripts/sync_js5.sh \"checkpoint message\"}"
repo="$(cd "$(dirname "$0")/.." && pwd)"
course_repo="${COURSE_REPO:-$repo/../info-7375-prompt-engineering-for-generative-ai}"
rel="fall-2026/shubham-b/js5-gate-register-run"
folder="$course_repo/$rel"

# Everything JS5 adds or changes. Paths not committed yet are skipped.
paths=(APPROVAL.md REGISTER.md BRIEF.md FAILURE_PREDICTION.md packet docs/js5 data/js5
       src tests/js5 tests/fixtures/js5 tests/conftest.py scripts/sync_js5.sh scripts/js3_liveness.py scripts/claim_graph.py scripts/check_links.py scripts/package_js5.sh
       pyproject.toml uv.lock)

cd "$repo"
present=()
for p in "${paths[@]}"; do [[ -n "$(git ls-files -- "$p")" ]] && present+=("$p"); done
if [[ -n "$(git status --porcelain --untracked-files=no -- "${present[@]}")" ]]; then
  echo "refusing: commit these JS5 paths in this repo first:" >&2
  git status --short --untracked-files=no -- "${present[@]}" >&2; exit 1
fi
# Draft material, private notes and transcripts never go to the course repo.
bad="$(git ls-files -- "${present[@]}" | grep -E 'FOR_SHUBHAM|FACTS_FOR|TA_FEEDBACK|transcript|\.jsonl\.claude|(^|/)private/' | grep -v '^src/' || true)"
[[ -z "$bad" ]] || { echo "refusing: draft or private files tracked:" >&2; echo "$bad" >&2; exit 1; }

[[ -d "$folder" ]] || { echo "missing $folder (commit 0 is the JS4 copy)" >&2; exit 1; }
git archive HEAD -- "${present[@]}" | tar -x -C "$folder"
# README, SOURCES and FRICTIONAL also log earlier layers: copy only their part above the JS4 section.
for f in README.md SOURCES.md FRICTIONAL.md; do
  grep -q "Job-Search Agent 5" "$f" || continue
  python3 - "$f" "$folder/$f" <<'PY'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
cut = re.search(r"\n#{1,2} Job-Search Agent 4\b", t)
open(sys.argv[2], "w", encoding="utf-8").write(re.sub(r"(\s|-)*$", "", t[: cut.start()] if cut else t) + "\n")
PY
done

cd "$course_repo"
if [[ -n "$(git diff --cached --name-only -- . ":(exclude)$rel")" ]]; then
  echo "refusing: the course repo has staged changes outside $rel" >&2; exit 1
fi
git add -- "$rel"
if git diff --cached --quiet -- "$rel"; then echo "nothing changed in $rel"; exit 0; fi
git commit -q -m "JS5: $msg" -- "$rel"
git log -1 --format='course-repo commit %h  %ci  %s'
echo "not pushed"
