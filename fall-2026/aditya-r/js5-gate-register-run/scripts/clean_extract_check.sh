#!/bin/sh
# Extract the ZIP into a clean temporary folder and run the documented commands there. Every regenerated output
# is compared byte-for-byte with the copy that came in the ZIP.
#   sh scripts/clean_extract_check.sh Raj_Aditya_INFO7375_JS5.zip
#   CASE_SENSITIVE=1 sh scripts/clean_extract_check.sh ...   (macOS: also on a case-sensitive APFS disk image)
set -eu
ZIP=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
if [ "${CASE_SENSITIVE:-0}" = 1 ]; then
  IMG=$(mktemp -d)/js5cs.sparseimage
  hdiutil create -quiet -size 400m -fs "Case-sensitive APFS" -volname js5cs -type SPARSE "${IMG%.sparseimage}"
  MNT=$(hdiutil attach -nobrowse "$IMG" | awk '/js5cs/ {print $NF}')
  T="$MNT/work"; mkdir -p "$T"
  echo "case-sensitive volume: $MNT ($(diskutil info "$MNT" | grep -i 'File System Personality' | sed 's/  */ /g'))"
else
  T=$(mktemp -d)
fi
unzip -q "$ZIP" -d "$T"
cp -R "$T/js5-gate-register-run" "$T/as_shipped"
cd "$T/js5-gate-register-run"
echo "python: $(python3 --version)  folder: (temporary)/js5-gate-register-run  files: $(find . -type f | wc -l | tr -d ' ')"
fail=0
step() { printf '%-58s' "$1"; }
cmpf() { if cmp -s "$1" "$T/as_shipped/$1"; then echo "  same: $1"; else echo "  DIFFERS: $1"; fail=1; fi; }
step "python3 -m unittest";  out=$(PYTHONDONTWRITEBYTECODE=1 python3 -m unittest 2>&1 >/dev/null | grep -E '^(Ran|OK|FAILED)' | tr '\n' ' '); echo "$out"; case "$out" in *OK*) ;; *) fail=1;; esac
step "python3 -m js5 run";   PYTHONDONTWRITEBYTECODE=1 python3 -m js5 run >/dev/null; echo "exit $?"
for f in proposal.json fingerprint.txt PROPOSAL.md screen.jsonl check.json filter_rejected_keys.txt; do cmpf "out/runs/production/$f"; done
step "python3 -m js5 run --rules S1.1 --name corrected"; PYTHONDONTWRITEBYTECODE=1 python3 -m js5 run --rules S1.1 --name corrected >/dev/null; echo "exit $?"
for f in proposal.json fingerprint.txt PROPOSAL.md screen.jsonl check.json filter_rejected_keys.txt; do cmpf "out/runs/corrected/$f"; done
step "python3 -m js5 gate (Aditya's recorded decision)"; g=$(PYTHONDONTWRITEBYTECODE=1 python3 -m js5 gate out/runs/production/proposal.json decisions/D-20261210-01.json --now 2026-12-10T04:59:23Z | grep -m1 '"status"' | tr -d ' ,'); echo "$g"; [ "$g" = '"status":"DEFERRED"' ] || fail=1
step "python3 -m js5 eval";  PYTHONDONTWRITEBYTECODE=1 python3 -m js5 eval >/dev/null; echo "exit $?"
for f in rows.csv summary.json; do cmpf "eval/results/$f"; done
step "python3 -m js5 failure"; PYTHONDONTWRITEBYTECODE=1 python3 -m js5 failure >/dev/null; echo "exit $?"
if diff -r evidence/controlled_failure/formal "$T/as_shipped/evidence/controlled_failure/formal" >/dev/null; then echo "  same: evidence/controlled_failure/formal/ (every file)"; else echo "  DIFFERS: evidence/controlled_failure/formal/"; fail=1; fi
step "python3 -m js5 failure2"; PYTHONDONTWRITEBYTECODE=1 python3 -m js5 failure2 >/dev/null; echo "exit $?"
if diff -r evidence/controlled_failure_2/formal "$T/as_shipped/evidence/controlled_failure_2/formal" >/dev/null; then echo "  same: evidence/controlled_failure_2/formal/ (every file)"; else echo "  DIFFERS: evidence/controlled_failure_2/formal/"; fail=1; fi
step "python3 scripts/verify_manifest.py"; if python3 -I scripts/verify_manifest.py >"$T/vm.txt"; then head -1 "$T/vm.txt"; else cat "$T/vm.txt"; fail=1; fi
step "python3 scripts/check_claims.py"; if PYTHONDONTWRITEBYTECODE=1 python3 -I scripts/check_claims.py >/dev/null; then echo "all recomputations match"; else echo "FAILED"; fail=1; fi
cmpf "claims/CLAIMS.md"
step "python3 scripts/check_links.py"; python3 -I scripts/check_links.py | head -1; python3 -I scripts/check_links.py >/dev/null || fail=1
step "tests in the log of this run"; echo "(see the unittest line above)"
step "leftover caches written by the run"; echo "$(find . -name __pycache__ -o -name '*.pyc' | wc -l | tr -d ' ')"
if [ "${CASE_SENSITIVE:-0}" = 1 ]; then cd /; hdiutil detach -quiet "$MNT"; fi
echo "RESULT: $([ $fail = 0 ] && echo ALL_OK || echo FAILURES)"
exit $fail
