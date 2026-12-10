#!/bin/sh
# Build the Canvas ZIP from ONE commit's JS5 folder (git archive), then compare the ZIP with that commit's tree:
# the same file list, and the same bytes for every file. Excluded by construction: anything not committed
# (.venv, caches, PAUSED, the PDFs, the transcript).
#   sh scripts/package.sh [COMMIT]          (default HEAD; OUT=... to change the ZIP path)
set -eu
HERE=$(cd "$(dirname "$0")/.." && pwd)
REL=fall-2026/aditya-r/js5-gate-register-run
COMMIT=$(git -C "$HERE" rev-parse "${1:-HEAD}")
TOP=$(git -C "$HERE" rev-parse --show-toplevel)
OUT=${OUT:-$(cd "$TOP/.." && pwd)/Raj_Aditya_INFO7375_JS5.zip}
rm -f "$OUT"
git -C "$TOP" archive --format=zip --prefix=js5-gate-register-run/ -o "$OUT" "$COMMIT:$REL"
python3 -I - "$OUT" "$COMMIT" "$REL" "$TOP" <<'PY'
import hashlib, subprocess, sys, zipfile
out, commit, rel, top = sys.argv[1:]
z = zipfile.ZipFile(out)
names = sorted(n[len("js5-gate-register-run/"):] for n in z.namelist() if not n.endswith("/"))
tree = sorted(subprocess.run(["git", "-C", top, "ls-tree", "-r", "--name-only", f"{commit}:{rel}"], capture_output=True, text=True, check=True).stdout.split("\n"))
tree = [t for t in tree if t]
same_list = names == tree
diff = []
for n in tree:
    blob = subprocess.run(["git", "-C", top, "show", f"{commit}:{rel}/{n}"], capture_output=True, check=True).stdout
    if hashlib.sha256(blob).digest() != hashlib.sha256(z.read("js5-gate-register-run/" + n)).digest():
        diff.append(n)
banned = [n for n in names if any(b in n for b in (".venv", "__pycache__", ".pyc", ".DS_Store", "PAUSED", ".pdf", ".env", "credential"))]
print(f"zip: {out}")
print(f"commit: {commit}")
print(f"zip sha256: {hashlib.sha256(open(out,'rb').read()).hexdigest()}")
print(f"files in zip: {len(names)}; files in commit tree: {len(tree)}; same list: {same_list}; byte differences: {len(diff)}; excluded-name hits: {banned}")
sys.exit(0 if same_list and not diff and not banned else 3)
PY
