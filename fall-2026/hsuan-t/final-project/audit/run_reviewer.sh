#!/usr/bin/env bash
# Runs the audit reviewer once (docs/09-audit-note.md).
# Why a script: the brief asks for a reviewer's findings, and a finding is only checkable when the
# exact prompt and inputs are saved. The reviewer is a fresh `claude -p` session with all tools off,
# no settings, no memory of the build: it sees only the text this script pipes in.
# Run from final-project/:  bash audit/run_reviewer.sh
set -euo pipefail
cd "$(dirname "$0")/.."
BRIEF="../../../_brief/Final Project — An Agentic System You Choose.md"   # course text, kept local (not ours to publish)
OUT=audit/reviewer-raw.txt
INPUT=$(mktemp)
TMPD=$(mktemp -d)
SYSTEM="You are a strict, independent reviewer of a student's agentic system. You did not help build it. Find real defects: places where the code does not do what the documents claim, safety or permission holes, evaluation claims stronger than the evidence, and requirements of the brief that are not met. For each finding give: an id (F1, F2, ...), severity (high/medium/low), the file and line or section, what is wrong, and a concrete scenario that shows it. Do not praise. Do not invent files you were not shown. End with a short list of things you could NOT check from text alone."
{
  echo "=== BRIEF (requirements excerpt) ==="
  sed -n '60,125p' "$BRIEF"
  for f in GATE.md EVAL_REPORT.md failure/PREMORTEM.md prompts/extract_system.md \
           agent/run.py agent/decide.py agent/quote_check.py agent/gate.py agent/budget.py \
           agent/extract.py agent/extraction.py agent/morning_list.py agent/state.py \
           agent/common/policy.py agent/common/net.py agent/claude/cli.py; do
    echo; echo "=== FILE: $f ==="; cat "$f"
  done
} > "$INPUT" 
STAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
( cd "$TMPD" && claude -p --model claude-opus-5-5 --tools "" --no-session-persistence \
    --setting-sources "" --strict-mcp-config --output-format text \
    --system-prompt "$SYSTEM" < "$INPUT" ) > "$OUT.tmp"
{ echo "# reviewer: claude -p --model claude-opus-5-5, tools off, started $STAMP"
  echo "# input: $(wc -c < "$INPUT") bytes, sha256 $(shasum -a 256 "$INPUT" | cut -d' ' -f1)"
  echo; cat "$OUT.tmp"; } > "$OUT"
rm -f "$OUT.tmp" "$INPUT"; rmdir "$TMPD"
echo "saved $OUT"
