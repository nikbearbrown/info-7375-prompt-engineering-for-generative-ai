#!/usr/bin/env python3
"""Checksum inventory of held-out attempt 1, so "preserved" is checkable.

Ashwin authorised one rerun of the held-out set on 2026-12-19 on condition that
every original log, manifest, subset and failure record survived it untouched.
A promise is not a check. This is the check.

    python3 scripts/heldout_inventory.py --write    # before the rerun
    python3 scripts/heldout_inventory.py            # after; exit 0 if nothing moved

`--write` refuses to overwrite an existing inventory. The inventory is the
before-picture; re-taking it after the rerun would compare the rerun with
itself and pass no matter what had been destroyed.

Exit 0 unchanged, 1 something moved, 2 misuse.
"""
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INVENTORY = os.path.join(ROOT, "eval", "heldout-attempt-1-inventory.json")

#: Everything attempt 1 wrote, plus the runner that wrote it. Directories are
#: walked; files are taken as they are.
COVERED = [
    "scripts/run_heldout.sh",
    "evidence/heldout-run.log",
    "evidence/heldout-attempt-1-pmset.txt",
    "evidence/runs/held-bad-config-deploy-03-a1",
    "evidence/runs/held-exhausted-connection-pool-03-a1",
    "evidence/runs/held-gc-pause-02-a1",
    "evidence/runs/held-queue-backlog-02-a1",
    "evidence/runs/held-slow-query-02-a1",
    "evidence/runs/held-slow-query-03-a1",
    "evidence/runs/held-stale-cache-03-a1",
    "evidence/model-calls/heldout-A",
    "results/heldout",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def collect():
    """path -> sha256, for every file under COVERED. Sorted, so it is stable."""
    found = {}
    for entry in COVERED:
        absolute = os.path.join(ROOT, entry)
        if os.path.isfile(absolute):
            found[entry] = sha256(absolute)
        elif os.path.isdir(absolute):
            for base, _dirs, names in os.walk(absolute):
                for name in sorted(names):
                    full = os.path.join(base, name)
                    found[os.path.relpath(full, ROOT)] = sha256(full)
        else:
            found[entry] = "MISSING"
    return dict(sorted(found.items()))


def write():
    if os.path.exists(INVENTORY):
        print("REFUSED: %s already exists." % os.path.relpath(INVENTORY, ROOT))
        print("The inventory is the before-picture. Re-taking it after a rerun")
        print("would compare the rerun with itself and could not fail.")
        return 2
    files = collect()
    missing = [p for p, h in files.items() if h == "MISSING"]
    payload = {
        "taken_at_for": "held-out attempt 1, 2026-12-18",
        "why": "Ashwin authorised one rerun on 2026-12-19 on condition that "
               "nothing from attempt 1 was overwritten. This records what "
               "attempt 1 left on disk so that can be verified afterwards.",
        "runner_sha256": files.get("scripts/run_heldout.sh"),
        "file_count": len(files),
        "files": files,
    }
    with open(INVENTORY, "w") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print("wrote %s" % os.path.relpath(INVENTORY, ROOT))
    print("  %d files" % len(files))
    if missing:
        print("  WARNING: %d listed path(s) absent: %s" % (len(missing), ", ".join(missing)))
    return 0


def verify():
    if not os.path.exists(INVENTORY):
        print("No inventory at %s -- run --write first." % os.path.relpath(INVENTORY, ROOT))
        return 2
    recorded = json.load(open(INVENTORY))["files"]
    now = collect()
    changed = sorted(p for p in recorded if now.get(p) != recorded[p])
    gone = sorted(p for p in recorded if p not in now)
    added = sorted(p for p in now if p not in recorded)
    if not changed:
        print("UNCHANGED. All %d attempt-1 files hash to what they did before "
              "the rerun." % len(recorded))
        if added:
            print("  (%d new file(s) alongside, which is expected: a rerun "
                  "writes to its own paths)" % len(added))
        return 0
    print("CHANGED. Attempt 1 was not preserved:")
    for path in changed:
        state = "MISSING" if path in gone or now.get(path) == "MISSING" else "different content"
        print("  %-70s %s" % (path, state))
    print()
    print("Do not re-take the inventory to make this pass. Recover the files.")
    return 1


def main(argv):
    if len(argv) > 2:
        print(__doc__)
        return 2
    if len(argv) == 2:
        if argv[1] != "--write":
            print(__doc__)
            return 2
        return write()
    return verify()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
