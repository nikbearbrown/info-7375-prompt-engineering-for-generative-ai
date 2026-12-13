"""Independent fingerprint check (CONTROLLED-FAILURE.md). It imports nothing from js4/ or js5/ and trusts nothing the
agent wrote about itself: it recomputes the SHA-256 of the proposal's shortlisted evidence from APPROVAL.md §3's field
list, compares it with the fingerprint in the latest approval for that run, and names every posting and field that
differs from the approved snapshot.

    python check/fingerprint_check.py runs/<run_id>/js5/proposal.json
Exit 0 = the approval still covers exactly this evidence; 1 = it does not (caught).
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ("key", "title", "location", "rules_verdict", "claude_verdict", "liveness", "liveness_checked_at")  # §3a


def recompute(p: dict) -> str:
    shortlisted = [x for x in p["items"] if x["key"] in p["shortlist"]]
    body = {"run_id": p["run_id"], "date": p["date"], "boards": sorted(p["boards"]),
            "postings": sorted(({f: x.get(f) for f in FIELDS} for x in shortlisted), key=lambda x: x["key"])}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def main(path: str) -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    prop = json.loads((ROOT / path).read_text(encoding="utf-8"))
    recs = [json.loads(x) for x in (ROOT / "evidence/approvals/approvals.jsonl").read_text(encoding="utf-8").splitlines()
            if x.strip()]
    approvals = [r for r in recs if r["run_id"] == prop["run_id"] and r["decision"] == "approve"]
    if not approvals:
        print("no approval for this run: nothing to check")
        return 1
    approved = max(approvals, key=lambda r: r["at"])
    actual = recompute(prop)
    print(f"proposal file:            {path}")
    print(f"fingerprint stored in it: {prop['fingerprint']}")
    print(f"fingerprint recomputed:   {actual}")
    print(f"approved fingerprint:     {approved['fingerprint']}  ({approved['approver']}, {approved['at']})")
    if actual == approved["fingerprint"]:
        print("CHECK PASSED: the approval covers exactly this shortlist and evidence")
        return 0
    print("CAUGHT: the approved fingerprint does not match the evidence in this file; the approval cannot authorize it")
    if prop["fingerprint"] != actual:
        print("  note: the file's own 'fingerprint' field is stale; it does not match the file's contents")
    snap = ROOT / "evidence" / "approvals" / f"{approved['fingerprint']}.json"
    if snap.exists():
        old = {x["key"]: x for x in json.loads(snap.read_text(encoding="utf-8"))["items"]}
        for x in prop["items"]:
            if x["key"] in prop["shortlist"] or x["key"] in old:
                for f in FIELDS[1:]:
                    if x["key"] in old and old[x["key"]].get(f) != x.get(f):
                        print(f"  changed: {x['key']} {f}: {old[x['key']].get(f)!r} -> {x.get(f)!r}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
