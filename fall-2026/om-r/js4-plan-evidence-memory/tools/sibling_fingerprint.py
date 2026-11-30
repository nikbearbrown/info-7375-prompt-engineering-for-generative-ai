"""Fingerprint JS1/JS2/JS3 (read-only to JS4): git HEAD, git status, and a
sha256 over every non-.git file's path+bytes. Run at the start and end of the
build; identical output = the siblings were not modified.

    python3 tools/sibling_fingerprint.py
"""
import hashlib
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import deps  # noqa: E402

for root in (deps.JS1_ROOT, deps.JS2_ROOT, deps.JS3_ROOT):
    h = hashlib.sha256()
    n = 0
    for f in sorted(root.rglob("*")):
        if ".git" in f.relative_to(root).parts or not f.is_file():
            continue
        h.update(str(f.relative_to(root)).encode() + b"\0" + f.read_bytes())
        n += 1
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    status = subprocess.run(["git", "-C", str(root), "status", "--porcelain"], capture_output=True, text=True).stdout
    print(f"{root.name}\n  HEAD {head}\n  files {n}  tree-sha256 {h.hexdigest()}\n  git status --porcelain: {status.strip() or '(clean)'}")
