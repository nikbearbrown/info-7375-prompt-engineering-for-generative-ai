"""Independent fingerprint check (CONTROLLED-FAILURE.md). It imports nothing from js4/ or js5/ and trusts nothing the
agent wrote about itself: it recomputes the SHA-256 of the proposal's shortlisted evidence from APPROVAL.md §3's field
list, compares it with the fingerprint in the approval FOR THIS PROPOSAL, and names every posting and field that
differs from the approved snapshot.

Which approval is "for this proposal" (Siddi's decision after the 08:54 false alarm, CONTROLLED-FAILURE.md): one for
the same run whose approved proposal was created at the same time as this one (`proposal_created_at` in the record, or
`created_at` in the approved snapshot for records written before that field existed), AND of the same kind: a seeded
approval never authorizes a real proposal, nor a real approval a seeded one. Kind comes from the record's explicit
`seeded` field, or for older records from the `_seeded_change` label inside the approved snapshot, never from a
file name. Before this change the check used the newest approval for the run, which raised a false alarm on the
real proposal once a seeded approval for the same run existed.

    python check/fingerprint_check.py runs/<run_id>/js5/proposal.json
Exit 0 = an approval for this proposal covers exactly this evidence; 1 = it does not (caught).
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


def kind_of_proposal(p: dict) -> str:
    return "seeded" if "_seeded_change" in p else "real"


def facts_of_approval(r: dict, snap: dict | None) -> tuple[str | None, str | None]:
    """(created_at of the proposal it approved, its kind), from the record first, else from the approved snapshot."""
    created = r.get("proposal_created_at") or (snap or {}).get("created_at")
    if "seeded" in r and r["seeded"] is not None:
        kind = "seeded" if r["seeded"] else "real"
    else:
        kind = kind_of_proposal(snap) if snap is not None else None
    return created, kind


def verify(prop: dict, records: list[dict], snapshot_of) -> tuple[bool, list[str]]:
    """snapshot_of(fingerprint) -> the approved proposal saved beside the record, or None."""
    actual, mine = recompute(prop), kind_of_proposal(prop)
    out = [f"proposal kind:            {mine}",
           f"fingerprint stored in it: {prop['fingerprint']}",
           f"fingerprint recomputed:   {actual}"]
    for_this = []
    for r in records:
        if r.get("run_id") == prop["run_id"] and r.get("decision") == "approve":
            snap = snapshot_of(r["fingerprint"])
            created, kind = facts_of_approval(r, snap)
            if created == prop.get("created_at"):
                for_this.append((r, kind, snap))
    if not for_this:
        out.append(f"NO APPROVAL names this proposal (run {prop['run_id']}, created {prop.get('created_at')}): "
                   "nothing authorizes it")
        return False, out
    same_kind = [t for t in for_this if t[1] == mine]
    r, kind, snap = max(same_kind or for_this, key=lambda t: t[0]["at"])
    out.append(f"approved fingerprint:     {r['fingerprint']}  ({r['approver']}, {r['at']}, {kind} approval)")
    problems = []
    if not same_kind:
        problems.append(f"only a {kind} approval names this {mine} proposal; a seeded approval cannot authorize a "
                        "real proposal, nor a real approval a seeded one")
    if actual != r["fingerprint"]:
        problems.append("the approved fingerprint does not match the evidence in this file; the approval cannot "
                        "authorize it")
    if not problems:
        out.append("CHECK PASSED: the approval for this proposal covers exactly this shortlist and evidence")
        return True, out
    out += [f"CAUGHT: {p}" for p in problems]
    if prop["fingerprint"] != actual:
        out.append("  note: the file's own 'fingerprint' field is stale; it does not match the file's contents")
    if actual != r["fingerprint"] and snap:
        old = {x["key"]: x for x in snap["items"]}
        for x in prop["items"]:
            if x["key"] in old and (x["key"] in prop["shortlist"] or x["key"] in snap["shortlist"]):
                for f in FIELDS[1:]:
                    if old[x["key"]].get(f) != x.get(f):
                        out.append(f"  changed: {x['key']} {f}: {old[x['key']].get(f)!r} -> {x.get(f)!r}")
    return False, out


def main(path: str) -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    prop = json.loads((ROOT / path).read_text(encoding="utf-8"))
    log = ROOT / "evidence/approvals/approvals.jsonl"
    recs = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()] if log.exists() else []

    def snapshot_of(fp: str):
        s = ROOT / "evidence" / "approvals" / f"{fp}.json"
        return json.loads(s.read_text(encoding="utf-8")) if s.exists() else None

    ok, lines = verify(prop, recs, snapshot_of)
    print(f"proposal file:            {path}")
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
