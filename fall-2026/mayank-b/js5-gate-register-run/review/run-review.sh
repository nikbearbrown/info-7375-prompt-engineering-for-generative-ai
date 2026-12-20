#!/usr/bin/env bash
# A1 reviewer: Claude Opus 5.5 via `claude -p`, read-only tools, on a CLEAN copy of the frozen review candidate
# (git archive of the given commit, with Mayank's prediction/decision option files removed so they cannot anchor it).
# Usage: bash review/run-review.sh <commit>    (run from js5-gate-register-run/)
set -euo pipefail
COMMIT="${1:?commit}"
HERE="$(pwd)"
WORK="$(mktemp -d)/review-copy"
mkdir -p "$WORK"
git -C .. archive "$COMMIT" js1-contract-and-watch js2-loop-tools-diff js3-filter-tool-score js4-plan-evidence-memory js5-gate-register-run \
  | tar -x -C "$WORK"
rm -f "$WORK/js5-gate-register-run/notes/AUDIT-PREDICTION-OPTIONS.md" "$WORK/js5-gate-register-run/notes/DECISION-OPTIONS.md" \
      "$WORK/js5-gate-register-run/notes/audit-predictions-mayank.md"
find "$WORK" -name ".env" -delete
test -f "$WORK/js5-gate-register-run/APPROVAL.md" || { echo "review copy has the wrong layout"; exit 1; }
if ls "$WORK"/js5-gate-register-run/notes/*OPTIONS* "$WORK"/js5-gate-register-run/notes/audit-predictions* 2>/dev/null; then echo "option/prediction files leaked"; exit 1; fi
cd "$WORK"
STARTED="$(date -u +%FT%TZ)"
claude -p "$(cat "$HERE/review/review-prompt.md")" --model claude-opus-5-5 \
  --allowedTools Read Grep Glob --disallowedTools Bash Edit Write NotebookEdit WebFetch WebSearch \
  --no-session-persistence --strict-mcp-config --output-format json > "$HERE/review/claude-review.raw.json"
cd "$HERE"
python3 -I - "$STARTED" "$COMMIT" <<'PY'
import json, sys
d = json.load(open("review/claude-review.raw.json"))
hdr = (f"<!-- Verbatim `result` field of claude-review.raw.json. Reviewer: claude -p --model claude-opus-5-5, read-only tools "
       f"(Read, Grep, Glob), no session persistence, no MCP. Started {sys.argv[1]}. Review candidate: commit {sys.argv[2]} "
       f"(clean git-archive copy, prediction/decision option files removed). Models used: {sorted(d.get('modelUsage', {}))}. Not edited. -->\n\n")
open("review/claude-review.md", "w").write(hdr + d["result"] + "\n")
print("turns", d.get("num_turns"), "duration_ms", d.get("duration_ms"), "models", sorted(d.get("modelUsage", {})))
PY
