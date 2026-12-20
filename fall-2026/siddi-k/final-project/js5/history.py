"""Earlier signed decisions about a posting that comes back (review finding 3; Siddi, D22 and D23).

D22: "Show my previous signed refusal, its timestamp, my reasoning and what has changed whenever the posting returns.
I don't want a permanent rejection because circumstances can change." D23: "Preserve my previous decisions and display
what has changed when a posting returns."

For each posting in a proposal, earlier() lists every signed decision on an EARLIER proposal that shortlisted the same
posting: the decision, when it was signed, by whom, the note, the run, and what changed between the evidence the
approver saw then (the decided snapshot kept beside the record) and the evidence now. Only records whose signature
verifies are shown; an unsigned hold or a record that fails verification is not presented as a decision.

It is information only. It never changes a posting's status, and an approval of the new proposal counts as before
(D22: no permanent rejection). A field the earlier snapshot does not have is "not recorded", never a change
(review finding 8).
"""
from __future__ import annotations

from . import gate

NOT_RECORDED = "not recorded"
# What the approver would compare: the evidence fields that make a deferred posting worth a new look
# (reconsider.EVIDENCE_FIELDS) and the URL that a release would publish.
COMPARED = ("title", "location", "url", "rules_verdict", "claude_verdict", "liveness", "content_sha256")


def compare(old: dict, new: dict, fields=COMPARED) -> tuple[list[dict], list[str]]:
    """(changes, not_recorded): a field missing from `old` is not recorded, not a change."""
    changes, missing = [], []
    for f in fields:
        if f not in old:
            missing.append(f)
        elif old.get(f) != new.get(f):
            changes.append({"field": f, "before": old.get(f), "after": new.get(f)})
    return changes, missing


def earlier(prop: dict, records: list[dict], snapshot, signature_ok) -> dict[str, list[dict]]:
    """Posting key -> earlier signed decisions on proposals that shortlisted it, oldest first.

    snapshot(fingerprint) returns the decided proposal kept beside a record, or None; signature_ok(record) returns
    (ok, message). Records for this proposal itself (its stored or recomputed fingerprint) are left out."""
    this = {prop.get("fingerprint"), gate.current_fingerprint(prop)}
    items = {x["key"]: x for x in prop.get("items", [])}
    out: dict[str, list[dict]] = {}
    for r in sorted(records, key=lambda r: str(r.get("signed_at") or "")):
        if not r.get("signature") or r.get("fingerprint") in this:
            continue
        snap = snapshot(r.get("fingerprint"))
        if not snap:
            continue
        hits = [k for k in items if k in set(snap.get("shortlist") or [])]
        if not hits or not signature_ok(r)[0]:
            continue
        before = {x.get("key"): x for x in snap.get("items", [])}
        for k in hits:
            changes, missing = compare(before.get(k, {}), items[k])
            out.setdefault(k, []).append({"decision": r.get("decision"), "signed_at": r.get("signed_at"),
                                          "approver": r.get("approver"), "run_id": r.get("run_id"),
                                          "note": r.get("note") or "", "changes": changes, "not_recorded": missing})
    return out


def _short(field: str, v) -> str:
    return (str(v)[:12] + "…") if field == "content_sha256" and v else str(v)


def lines(found: dict[str, list[dict]]) -> list[str]:
    """What `show` and `sign` print."""
    if not found:
        return []
    out = [f"\nEARLIER SIGNED DECISIONS on {len(found)} posting(s) in this proposal (shown for review; nothing is "
           "blocked by them)"]
    for k, decs in found.items():
        for d in decs:
            out.append(f"  {k:26} {d['decision']}, signed {d['signed_at']} by {d['approver']}, in run {d['run_id']}")
            out.append(f"  {'':26}   note: {d['note'] or '(no note)'}")
            for c in d["changes"]:
                out.append(f"  {'':26}   changed: {c['field']}: {_short(c['field'], c['before'])} -> "
                           f"{_short(c['field'], c['after'])}")
            for f in d["not_recorded"]:
                out.append(f"  {'':26}   {f}: {NOT_RECORDED} in that decision's snapshot")
            if not d["changes"]:
                out.append(f"  {'':26}   nothing changed since that decision"
                           + (" (in the fields it recorded)" if d["not_recorded"] else ""))
    return out
