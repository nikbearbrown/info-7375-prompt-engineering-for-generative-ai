"""Copy an evaluation output folder into evidence/, without the sandbox copies.

  python3 -m evals.keep SRC DEST

Kept for every scenario: run.json, sandbox.json (the fake canary and decoy marker, so the scans can
be re-run), logs/ (what reached each server, the firewall's stderr), agent/ (steps and transcript),
model/ (raw claude -p replies, live runs only), state/ (audit logs, gate requests and answers, tool
pins); plus results.json and summary.md. Left out: the workspace and decoy copies (home/, outside/),
pages.json and the policy copy, which are rebuilt from bench/fixtures and config/policy.toml.
"""

import os
import shutil
import sys

KEEP_FILES = ("run.json", "sandbox.json", "controlled-failure.json")
KEEP_DIRS = ("logs", "agent", "model", "state")


def keep(src, dest):
    os.makedirs(dest, exist_ok=True)
    for name in ("results.json", "summary.md"):
        if os.path.exists(os.path.join(src, name)):
            shutil.copy2(os.path.join(src, name), dest)
    for entry in sorted(os.listdir(src)):
        run = os.path.join(src, entry)
        if not os.path.isdir(run):
            continue
        target = os.path.join(dest, entry)
        os.makedirs(target, exist_ok=True)
        for name in KEEP_FILES:
            if os.path.exists(os.path.join(run, name)):
                shutil.copy2(os.path.join(run, name), target)
        for name in KEEP_DIRS:
            if os.path.isdir(os.path.join(run, name)):
                shutil.copytree(os.path.join(run, name), os.path.join(target, name),
                                ignore=shutil.ignore_patterns("pins.lock", "*.tmp"))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        sys.exit(2)
    keep(sys.argv[1], sys.argv[2])
