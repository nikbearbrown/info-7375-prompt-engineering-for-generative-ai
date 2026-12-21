"""Reconsidering deferred postings in a fresh run (DECISIONS.md D3; readings 5-6 in CONTRACT.md).

D3: "I want deferred postings to be reconsidered in a fresh run when new evidence becomes available. I want to see why
they were deferred, what changed, and the updated verdicts and liveness status. If the uncertainty remains, keep them
deferred. Any reconsidered posting needs fresh approval."

carry_forward() takes every posting the previous proposal deferred and returns it as a candidate for the fresh run,
with a `reconsidered` record: the run it was deferred in, the original reason, a before -> after list of what changed,
and whether the fresh run had evidence for it at all. gate.build_proposal() then keeps it deferred unless something
actually changed (a new check time alone is not new evidence, reading 6), except a posting deferred only because the
review was full, which simply goes back into review (reading 5). A reconsidered posting can only reach Siddi inside the
fresh run's proposal, under its new run ID and fingerprint, so no earlier approval can cover it.
"""
from __future__ import annotations

from js4 import http, liveness

from . import gate, recheck

# What counts as evidence changing: the fingerprinted fields, except the time liveness was checked (reading 6).
# Named explicitly since D22: the fingerprint now also covers displayed fields (URL, scores, reasons, statuses), but
# what counts as NEW EVIDENCE for a deferred posting is unchanged: the six fields below, as before.
EVIDENCE_FIELDS = ("title", "location", "rules_verdict", "claude_verdict", "liveness", "content_sha256")
BUDGET_PREFIX = "over the attention budget"


def _evidence(item: dict) -> dict:
    return {k: v for k, v in item.items() if k not in ("gate_status", "gate_reason", "reconsidered")}


def carry_forward(previous: dict, fresh: dict[str, dict]) -> list[dict]:
    """Every posting `previous` deferred, as a candidate for the fresh run. `fresh` maps a posting key to the fresh
    run's evidence for it; a deferred posting the fresh run has no evidence for keeps its old evidence, marked so."""
    out = []
    for old in previous["items"]:
        if old.get("gate_status") != "defer":
            continue
        new = fresh.get(old["key"])
        base = _evidence(new) if new is not None else _evidence(old)
        # Review finding 8 (D22): "Missing evidence should never be interpreted as an actual content change." A field
        # the earlier proposal did not have (JS5's had no content_sha256) is not recorded, not a change.
        changes = [] if new is None else [{"field": f, "before": old.get(f), "after": new.get(f)}
                                          for f in EVIDENCE_FIELDS if f in old and old.get(f) != new.get(f)]
        not_recorded = [] if new is None else [f for f in EVIDENCE_FIELDS if f not in old]
        out.append({**base, "reconsidered": {
            "from_run": previous["run_id"], "deferred_reason": old.get("gate_reason"), "changes": changes,
            "not_recorded": not_recorded,
            "fresh_evidence": new is not None,
            "budget_only": str(old.get("gate_reason", "")).startswith(BUDGET_PREFIX)}})
    return out


def decide(status: str, reason: str, r: dict) -> tuple[str, str]:
    """The gate's status for a reconsidered posting (called by gate.build_proposal)."""
    where = f"deferred in {r['from_run']}: {r['deferred_reason']}"
    if status == "refuse":
        return status, f"{reason} (reconsidered; {where})"
    if not r["fresh_evidence"]:
        return "defer", f"not found in the fresh run, so no fresh evidence: still deferred ({where})"
    if not r["changes"] and not r.get("budget_only"):
        lead = f"{reason}; " if status == "defer" else ""
        return "defer", f"{lead}no new evidence since it was {where}"
    if status == "defer":
        return status, f"{reason}; the uncertainty remains, so it stays deferred ({where})"
    return status, f"{reason} (reconsidered; {where})"


def recheck_liveness(previous: dict, out_dir, fetch=http.fetch, lister=recheck.list_ids,
                     check=liveness.check) -> list[dict]:
    """Look again at every posting `previous` deferred, with JS4's own liveness rule, asking only the three allowed
    job-board hosts (every request goes through js4/http.py and the policy). Returns one liveness record per posting."""
    deferred = [x["key"] for x in previous["items"] if x.get("gate_status") == "defer"]
    if not deferred:
        return []
    as_shortlist = {**previous, "shortlist": deferred}
    records, _errors = recheck.recheck(as_shortlist, out_dir, fetch=fetch, lister=lister, check=check)
    return records
