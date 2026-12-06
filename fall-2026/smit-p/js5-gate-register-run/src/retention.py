"""Retention rule from REGISTER.md: raw responses older than 30 days are deleted on the local machine;
files committed as graded evidence stay in the repository.

    python3 src/retention.py             # dry run: lists what would be deleted
    python3 src/retention.py --delete    # deletes them

Only UNTRACKED files under runs/*/raw/ and private/ are candidates; anything git tracks is evidence
and is listed as "kept (committed evidence)".
"""
import argparse
import os
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = 30


def tracked(path):
    return subprocess.run(["git", "ls-files", "--error-unmatch", path], cwd=ROOT,
                          capture_output=True).returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--delete", action="store_true")
    a = ap.parse_args()
    cutoff = time.time() - DAYS * 86400
    for base in ("runs", "private"):
        for d, _, files in os.walk(os.path.join(ROOT, base)):
            if base == "runs" and os.path.basename(d) != "raw":
                continue
            for f in files:
                p = os.path.join(d, f)
                rel = os.path.relpath(p, ROOT)
                if os.path.getmtime(p) >= cutoff:
                    continue
                if tracked(rel):
                    print("kept (committed evidence):", rel)
                elif a.delete:
                    os.remove(p)
                    print("deleted:", rel)
                else:
                    print("would delete:", rel)


if __name__ == "__main__":
    main()
