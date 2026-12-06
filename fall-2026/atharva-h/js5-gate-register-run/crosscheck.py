"""An independent check of the decision log against the sitting records (FAILURE.md, the controlled failure).

    python3 crosscheck.py [ROOT]      ROOT defaults to this folder; pass a scratch workspace to check a copy

What it compares: every approve, refuse, or defer line in ROOT/state/approvals.jsonl is matched, by sitting,
posting key, and decision, against the decisions in that sitting's own record, ROOT/runs/<sitting>/sitting.json.
It also checks the other direction: every decision in a sitting record must have exactly one matching log line.

Why it is independent of the gate: it does not import gate.py or any module gate.py imports. It reads the two
files' formats and nothing else, and it reaches no conclusion about expiry, fingerprints, or authorization.

What it cannot show (FAILURE.md):
- Who typed a decision. It checks that two local files agree. Someone able to edit the log and the sitting
  record together would pass it.
- Every field of an approval line. A sitting record keeps only the key, the decision, and the review seconds,
  so a forged line that matches those three is not caught.
- Revocations. A revoke line has no sitting record; those lines are counted as unchecked, not passed.

Read-only. It prints JSON with no names or typed prefixes (log lines are named by line number) and exits 1
if anything is flagged, 0 if the two files agree.
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECISIONS = ("approve", "refuse", "defer")


def read_log(root):
    path = os.path.join(root, "state", "approvals.jsonl")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [(n, json.loads(line)) for n, line in enumerate(f, 1) if line.strip()]


def read_sittings(root):
    """{sitting id: record}. A record whose folder name and 'sitting' field disagree is reported, not trusted."""
    sittings, problems = {}, []
    for path in sorted(glob.glob(os.path.join(root, "runs", "*_sitting*", "sitting.json"))):
        folder = os.path.basename(os.path.dirname(path))
        with open(path, encoding="utf-8") as f:
            record = json.load(f)
        if record.get("sitting") != folder:
            problems.append({"sitting": folder, "problem": f"the record names sitting {record.get('sitting')!r}, not its folder"})
            continue
        sittings[folder] = record
    return sittings, problems


def crosscheck(root):
    log = read_log(root)
    sittings, flags = read_sittings(root)
    matched, unchecked_revocations, seen = 0, 0, {}
    for n, e in log:
        decision, key, sitting = e.get("decision"), e.get("key"), e.get("sitting")
        if decision == "revoke":
            unchecked_revocations += 1
            continue
        where = {"line": n, "key": key, "sitting": sitting, "log_decision": decision}
        if decision not in DECISIONS:
            flags.append(dict(where, problem="not a recognised decision"))
            continue
        if not sitting:
            flags.append(dict(where, problem="the line names no sitting"))
            continue
        record = sittings.get(sitting)
        if record is None:
            flags.append(dict(where, problem="no sitting record for this sitting"))
            continue
        if e.get("proposal_fingerprint") != record.get("proposal_fingerprint"):
            flags.append(dict(where, problem="the line's proposal fingerprint differs from the sitting record's"))
            continue
        recorded = [d["decision"] for d in record.get("decisions", []) if d.get("key") == key]
        if not recorded:
            flags.append(dict(where, problem="the sitting record has no decision for this key"))
            continue
        if decision not in recorded:
            flags.append(dict(where, sitting_decision=recorded, problem="conflict: the sitting record holds a different decision"))
            continue
        if (sitting, key, decision) in seen:
            flags.append(dict(where, problem=f"duplicate of line {seen[(sitting, key, decision)]}"))
            continue
        seen[(sitting, key, decision)] = n
        matched += 1
    for sitting, record in sorted(sittings.items()):
        for d in record.get("decisions", []):
            if (sitting, d.get("key"), d.get("decision")) not in seen:
                flags.append({"sitting": sitting, "key": d.get("key"), "sitting_decision": d.get("decision"),
                              "problem": "a sitting decision with no matching log line"})
    return {"root": os.path.realpath(root), "log_lines": len(log), "sitting_records": len(sittings),
            "matched": matched, "unchecked_revocations": unchecked_revocations, "flags": flags,
            "result": "flagged" if flags else "the log and the sitting records agree"}


def main(argv):
    root = argv[0] if argv else HERE
    report = crosscheck(root)
    print(json.dumps(report, indent=1, sort_keys=True))
    return 1 if report["flags"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
