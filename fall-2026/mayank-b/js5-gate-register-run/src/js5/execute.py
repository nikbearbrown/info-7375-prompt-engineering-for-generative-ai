"""The effect boundary (APPROVAL.md §2): fresh fingerprint, predicate, atomic consumption, then one write."""
from __future__ import annotations

import copy
import json
import os
from datetime import datetime
from pathlib import Path

from . import canon, fresh, gate
from .gate import fmt_utc
from .policy import write_path

SCOPE_FILES = {
    "filter_sha256": "config/filter.json",
    "claim_rules_sha256": "config/claim-rules.json",
    "skip_rules_sha256": "config/skip-rules.json",
    "boards_sha256": "config/boards.json",
    "persona_sha256": "persona/priya-nair.resume.json",
    "rules_code_sha256": ("src/js5/rules.py", "src/js5/readings.py", "src/jsa3/filter.py", "src/js5/textnorm.py"),
}


def scope_hashes(root) -> dict:
    out = {}
    for k, v in SCOPE_FILES.items():
        files = v if isinstance(v, tuple) else (v,)
        out[k] = canon.sha256_bytes(b"".join(Path(root, f).read_bytes() for f in files))
    return out


def fresh_proposal(root, proposal: dict, fetch) -> tuple[dict, list[dict], list[dict]]:
    """The proposal as it would be built from what is true NOW: listed postings re-derived by fresh.py,
    scope hashes re-read from disk. Everything else as stored."""
    now_p = copy.deepcopy(proposal)
    listed = proposal["items"] + proposal["queued"]
    got, log = fresh.fetch_fields(listed, fetch=fetch)
    changes = fresh.diff(listed, got)
    n = len(proposal["items"])
    for dst, src in zip(now_p["items"] + now_p["queued"], got):
        dst.update({k: src[k] for k in fresh.DATA_FIELDS})
    cur = scope_hashes(root)
    for k, v in cur.items():
        if proposal["scope"].get(k) != v:
            changes.append({"board": "scope", "id": k, "title": None, "field": k, "approved": proposal["scope"].get(k), "now": v})
        now_p["scope"][k] = v
    assert len(now_p["items"]) == n
    return now_p, changes, log


def execute(root, decision: dict | None, proposal: dict, now: datetime, fetch, run_dir: Path, *,
            allow_simulated: bool = False) -> dict:
    """allow_simulated is True only in tests/; the CLI never sets it (review finding 1)."""
    result = {"at": fmt_utc(now), "decision_id": (decision or {}).get("decision_id"), "proposal_id": proposal["proposal_id"],
              "approved_fingerprint": (decision or {}).get("fingerprint"), "stored_fingerprint": proposal["fingerprint"]}
    if canon.fingerprint(proposal) != proposal["fingerprint"]:
        result.update(outcome="refused", reasons=["stored proposal does not match its own fingerprint (edited after building)"])
        return _record(run_dir, result)
    did = (decision or {}).get("decision_id", "")
    revoked = bool(did) and gate.is_revoked(root, did)
    target = write_path(root, f"shortlist/approved-{now.strftime('%Y-%m-%d')}.json")
    # Cheap checks first: no network request for an approval that is already dead (Mayank's prediction).
    early = gate.precheck(decision, now, revoked=revoked, used=bool(did) and gate.is_used(root, did),
                          allow_simulated=allow_simulated)
    if target.exists():                                            # review finding 11: refuse before burning anything
        early.append(f"a shortlist for {now.strftime('%Y-%m-%d')} already exists; this approval was not used")
    if early:
        result.update(outcome="refused", reasons=early, requests=[], note="refused before any network request")
        return _record(run_dir, result)
    now_p, changes, log = fresh_proposal(root, proposal, fetch)
    fresh_fp = canon.fingerprint(now_p)
    result.update(fresh_fingerprint=fresh_fp, requests=log, changes=changes)
    ok, reasons = gate.predicate(decision, fresh_fp, now, revoked=revoked,
                                 used=bool(did) and gate.is_used(root, did), allow_simulated=allow_simulated)
    if not ok:
        result.update(outcome="refused", reasons=reasons,
                      next="return to review: rebuild the proposal and decide again" if changes else None)
        return _record(run_dir, result)
    if not gate.consume(root, did, {"at": fmt_utc(now), "proposal_id": proposal["proposal_id"]}):
        result.update(outcome="refused", reasons=["already used: an approval authorizes one write (lost the race)"])
        return _record(run_dir, result)
    target.parent.mkdir(parents=True, exist_ok=True)
    body = {"decision_id": did, "proposal_id": proposal["proposal_id"], "fingerprint": fresh_fp,
            "approved_by": decision["approver"], "approved_at": decision["decided_at"], "written_at": fmt_utc(now),
            "data": proposal["scope"]["data"], "approved_items": proposal["items"],
            "queued_not_reviewed": proposal["queued"], "held_by_agent": proposal["held"]}
    try:
        fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:                                        # another approval won the same day's file
        gate.release(root, did)
        result.update(outcome="refused", reasons=[f"a shortlist for {now.strftime('%Y-%m-%d')} was written meanwhile; this approval was not used"])
        return _record(run_dir, result)
    with os.fdopen(fd, "w") as f:
        json.dump(body, f, indent=1, ensure_ascii=False)
    result.update(outcome="written", shortlist=str(target.relative_to(Path(root).resolve())), reasons=[])
    return _record(run_dir, result)


def _record(run_dir: Path, result: dict) -> dict:
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "execute.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    return result
