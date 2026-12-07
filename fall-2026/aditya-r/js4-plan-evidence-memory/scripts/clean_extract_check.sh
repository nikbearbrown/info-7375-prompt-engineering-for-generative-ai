#!/bin/sh
# Extract ONLY this folder, as committed, into a fresh temporary directory; make a new venv there; run the tests,
# the mutation check and the offline replay check (PLAN E19). Nothing outside the extraction is read at runtime.
#   sh scripts/clean_extract_check.sh [COMMIT]      (default HEAD)
set -eu
HERE=$(cd "$(dirname "$0")/.." && pwd)
TOP=$(git -C "$HERE" rev-parse --show-toplevel)
COMMIT=${1:-HEAD}
REL=fall-2026/aditya-r/js4-plan-evidence-memory
TMP=$(mktemp -d)
git -C "$TOP" archive --format=tar --prefix=js4-plan-evidence-memory/ "$COMMIT:$REL" | tar -x -C "$TMP"
cd "$TMP/js4-plan-evidence-memory"
echo "extracted $(git -C "$HERE" rev-parse --short "$COMMIT"):$REL to a fresh directory ($(find . -type f | wc -l | tr -d ' ') files)"
python3 -m venv .venv >/dev/null && .venv/bin/pip -q install -r requirements.txt 2>&1 | grep -v -i 'notice' || true
.venv/bin/python --version
.venv/bin/python -m pytest -q -p no:cacheprovider 2>&1 | tail -1
.venv/bin/python tests/mutation_check.py 2>&1 | sed -n '/=== mutation check ===/,$p'
.venv/bin/python -m js4.run offline --check | tail -22
echo "clean extraction check finished (exit codes above); removing $TMP"
cd / && rm -rf "$TMP"
