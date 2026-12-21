#!/usr/bin/env python3
"""Has anything frozen moved since the freeze?

A freeze that is only written down is a promise. This recomputes it.

`eval/FREEZE.md` records a fingerprint over every file that defines the system
the numbers came from: the prompts, the model configuration, the agent loop and
gate, the selection rule, the scoring rubric and the evaluation programs. This
script hashes those files now and compares, file by file, so a reader can tell
whether the held-out result was produced by the same system as the development
results, or whether something moved in between.

    python3 scripts/verify_freeze.py          # exit 0 if nothing moved
    python3 scripts/verify_freeze.py --json
    python3 scripts/verify_freeze.py --write  # record a NEW freeze (see below)

**--write is not a repair.** If this reports drift, the honest responses are to
revert the change, or to declare a new freeze and re-run everything measured
under the old one. Re-stamping the file so the check passes would convert a real
warning into a decoration, and the results either side of it would silently stop
being comparable.
"""

import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
STAMP = os.path.join(PROJECT_ROOT, "eval", "freeze.json")

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def current():
    from eval import harness  # noqa: WPS433  -- after sys.path is set
    return harness.freeze_stamp(project_root=PROJECT_ROOT)


def load_stamp():
    try:
        with open(STAMP, encoding="utf-8") as handle:
            return json.load(handle), None
    except OSError:
        return None, "no freeze on record at %s" % os.path.relpath(STAMP, PROJECT_ROOT)
    except ValueError as exc:
        return None, "freeze stamp is not readable JSON: %s" % exc


def compare(recorded, now):
    was = dict((f["path"], f["sha256"]) for f in recorded.get("files", []))
    has = dict((f["path"], f["sha256"]) for f in now.get("files", []))
    changed = sorted(p for p in was if p in has and was[p] != has[p])
    removed = sorted(p for p in was if p not in has)
    added = sorted(p for p in has if p not in was)
    return {
        "fingerprint_recorded": recorded.get("fingerprint"),
        "fingerprint_now": now.get("fingerprint"),
        "matches": recorded.get("fingerprint") == now.get("fingerprint"),
        "changed": changed,
        "removed_from_the_freeze_set": removed,
        "added_to_the_freeze_set": added,
        "files_missing_on_disk": now.get("files_missing", []),
        "freeze_id": recorded.get("freeze_id"),
        "frozen_at": recorded.get("frozen_at"),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--write", action="store_true",
                        help="record a NEW freeze; read the docstring first")
    parser.add_argument("--freeze-id", default=None)
    args = parser.parse_args(argv)

    now = current()

    if args.write:
        stamp = dict(now)
        stamp["freeze_id"] = args.freeze_id or now.get("freeze_id")
        stamp["frozen_at"] = os.environ.get("TRACECASE_FREEZE_AT") or "unset"
        stamp["how_to_verify"] = "python3 scripts/verify_freeze.py"
        stamp["what_this_covers"] = (
            "every file that defines the system the numbers came from: prompts, "
            "model configuration, agent loop, gate, checker, tools, selection rule, "
            "scoring rubric, evaluation programs and the contract"
        )
        stamp["what_this_does_not_cover"] = (
            "the fault catalogue and the scenario bundles (inputs, not the system), "
            "the run records and label files (outputs), and the console"
        )
        with open(STAMP, "w", encoding="utf-8") as handle:
            json.dump(stamp, handle, indent=2)
            handle.write("\n")
        print("recorded freeze %s" % (stamp["freeze_id"] or "(unlabelled)"))
        print("  %d files, fingerprint %s" % (len(stamp["files"]), stamp["fingerprint"]))
        return 0

    recorded, error = load_stamp()
    if error:
        print(error)
        print("run: python3 scripts/verify_freeze.py --write --freeze-id <label>")
        return 1

    result = compare(recorded, now)
    if args.json:
        json.dump(result, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 0 if result["matches"] else 1

    print("freeze %s, declared %s"
          % (result["freeze_id"] or "(unlabelled)", result["frozen_at"] or "?"))
    print("  recorded : %s" % result["fingerprint_recorded"])
    print("  now      : %s" % result["fingerprint_now"])
    print("  files    : %d" % len(now.get("files", [])))
    print()
    if result["matches"]:
        print("UNCHANGED. Every frozen file hashes to what it did at the freeze, so a")
        print("result produced now is comparable with one produced then.")
        return 0

    print("DRIFT. The frozen set is not what it was.")
    for label, key in (("changed since the freeze", "changed"),
                       ("no longer in the freeze set", "removed_from_the_freeze_set"),
                       ("added to the freeze set", "added_to_the_freeze_set"),
                       ("named by the freeze but missing on disk", "files_missing_on_disk")):
        if result[key]:
            print("\n  %s:" % label)
            for path in result[key]:
                print("    %s" % path)
    print()
    print("Results produced before and after this point were not produced by the same")
    print("system and their numbers are not comparable. Revert the change, or declare a")
    print("new freeze and re-run everything measured under the old one. Re-stamping the")
    print("file to silence this turns a real warning into a decoration.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
