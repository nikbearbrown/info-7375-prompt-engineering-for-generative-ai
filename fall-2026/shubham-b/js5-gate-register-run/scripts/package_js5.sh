#!/usr/bin/env bash
# Checks the committed JS5 course folder and, only with "zip", builds the Canvas zip from the
# course repository's committed HEAD (so the zip is exactly the commit named on Canvas).
# Run from the development repository. It never commits, pushes or uploads.
# Usage: scripts/package_js5.sh check   # placeholders + privacy scans, no zip
#        scripts/package_js5.sh zip     # the same checks, then the zip
set -euo pipefail

mode="${1:-check}"
[[ "$mode" == check || "$mode" == zip ]] || { echo "usage: $0 check|zip" >&2; exit 2; }
repo="$(cd "$(dirname "$0")/.." && pwd)"
course_repo="${COURSE_REPO:-$repo/../info-7375-prompt-engineering-for-generative-ai}"
rel="fall-2026/shubham-b/js5-gate-register-run"
zip_path="$repo/../Bagwe_Shubham_INFO7375_JS5.zip"
fail=0

cd "$course_repo"
[[ -d "$rel" ]] || { echo "missing $course_repo/$rel" >&2; exit 1; }
if [[ -n "$(git status --porcelain -- "$rel")" ]]; then
  echo "FAIL: $rel has uncommitted changes in the course repo:" >&2
  git status --short -- "$rel" >&2; fail=1
fi
commit="$(git rev-parse HEAD)"
files="$(git ls-tree -r --name-only HEAD -- "$rel")"

# 1. Owner sections still unwritten.
markers='to be written by Shubham Bagwe|Signed or withheld: ____|DRAFT FOR SHUBHAM BAGWE TO CONFIRM'
hits="$(git grep -n -i -E "$markers" HEAD -- "$rel" | grep -v -E "/docs/js5/REVIEW_|/scripts/package_js" || true)"
if [[ -n "$hits" ]]; then echo "FAIL: owner sections not yet written:"; echo "$hits" | sed "s|HEAD:$rel/|  |"; fail=1; fi

# 2. Private or draft files that must never be submitted.
bad="$(echo "$files" | grep -E 'FOR_SHUBHAM|FACTS_FOR|TA_FEEDBACK|transcript|(^|/)private/|(^|/)resume\.json$' || true)"
if [[ -n "$bad" ]]; then echo "FAIL: private or draft files tracked:"; echo "$bad"; fail=1; fi

# 3. Personal details in file contents: this machine's home path, its name, the git e-mail.
#    Read at run time so this script holds none of them; fake paths such as /Users/x are fine.
pat="$(printf '%s|%s|%s' "$HOME/" "$(hostname -s)" "$(git config user.email)" | sed 's/[.]/[.]/g')"
pii="$(git grep -n -I -E "$pat" HEAD -- "$rel" || true)"
if [[ -n "$pii" ]]; then echo "FAIL: personal path, machine name or e-mail:"; echo "$pii" | sed "s|HEAD:$rel/|  |" | cut -c1-200; fail=1; fi

# 4. Development-repository hashes: allowed only where a record or the review quotes them.
#    The list is read at run time from the committed review's F1 line, so this script holds none.
dev="$(git show "HEAD:$rel/docs/js5/REVIEW_2026-12-13.md" | grep -m1 -E '^- What: .*cite commits' \
  | sed -E 's/.*cite commits ([^.]*)[.].*/\1/' | grep -oE '`[0-9a-f]{7}`' | tr -d '`' | paste -sd'|' -)"
[[ -n "$dev" ]] || { echo "FAIL: could not read the F1 hash list from docs/js5/REVIEW_2026-12-13.md"; fail=1; }
devhits="$([[ -n "$dev" ]] && git grep -n -I -E "$dev" HEAD -- "$rel" \
  | grep -v -E "^HEAD:$rel/(data/js5/|docs/js5/REVIEW_|packet/audit-note\.md)" || true)"
if [[ -n "$devhits" ]]; then echo "WARN: development-repo hashes outside records/review/audit note:"; echo "$devhits" | sed "s|HEAD:$rel/|  |" | cut -c1-200; fi

ahead="$(git rev-list --count '@{upstream}..HEAD' 2>/dev/null || echo '?')"
echo "course commit: $commit (ahead of upstream: $ahead, as of the last fetch)"
echo "tracked files in folder: $(echo "$files" | wc -l | tr -d ' ')"
[[ "$fail" == 0 ]] || { echo "not packaged: fix the FAIL lines above" >&2; exit 1; }
echo "checks passed"

if [[ "$mode" == zip ]]; then
  rm -f "$zip_path"
  git archive --format=zip --prefix="$(basename "$rel")/" -o "$zip_path" "HEAD:$rel"
  echo "zip: $zip_path (course commit $commit)"
  echo "Next, by hand: push the course repo, then name $commit on Canvas."
fi
