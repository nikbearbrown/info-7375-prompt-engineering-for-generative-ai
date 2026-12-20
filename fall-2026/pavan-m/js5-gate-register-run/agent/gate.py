"""JS5 approval gate (APPROVAL.md sections 3-7).

    fingerprint(proposal)            SHA-256 of the exact proposal (section 3)
    build_proposal(run_dir, ...)     KEEP postings of one JS4 run, minus human exclusions (section 2)
    check_approval(proposal, ...)    the approval predicate (sections 4, 5, 7)

The gate only reads. It never moves a posting anywhere; APPROVED means a human may move eligible
postings into their own tracking list (section 6). Pure functions: callers pass in "now", the
current memory version, liveness status and the newest board ids, so tests need no files or clock.
"""

import hashlib
import json
from datetime import datetime
from pathlib import Path

VERDICTS = ("APPROVED", "NO", "NOT_YET", "SOMEONE_ELSE")
POSTING_FIELDS = ("board", "id", "title", "location", "decision_score")
# Section 4: the agent, Claude / Claude Code, and the fictional persona cannot approve.
NOT_APPROVERS = frozenset({"agent", "claude", "claude code", "alex morgan"})
REQUIRED_RECORD_FIELDS = ("fingerprint", "approver", "approved_at", "expiry", "verdict", "memory_version")


# ---------- Fingerprint (section 3) ----------

def _posting_record(p):
    """One posting with exactly the section-3 fields, in section-3 order; id as a string."""
    return {"board": p["board"], "id": str(p["id"]), "title": p["title"],
            "location": p["location"], "decision_score": p["decision_score"]}


def canonical_json(proposal) -> str:
    postings = sorted((_posting_record(p) for p in proposal["postings"]),
                      key=lambda r: (r["board"], r["id"]))
    payload = {"scope": sorted(proposal["scope"]), "run_id": proposal["run_id"],
               "expiry": proposal["expiry"], "postings": postings}
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=False)


def fingerprint(proposal) -> str:
    return hashlib.sha256(canonical_json(proposal).encode("utf-8")).hexdigest()


# ---------- Proposal (section 2) ----------

def build_proposal(run_dir, scope, exclude_ids=(), expiry=None):
    """KEEP postings of one run whose board is in scope, minus excluded ids.

    Raises ValueError if an excluded id is not a KEEP posting of this run, so a mistyped
    exclusion cannot silently leave the proposal unchanged.
    """
    run_dir = Path(run_dir)
    if expiry is None:
        raise ValueError("a proposal needs an expiry (APPROVAL.md section 2)")
    scope = list(scope)
    exclude = {str(i) for i in exclude_ids}
    keeps = []
    with open(run_dir / "decisions.jsonl", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                d = json.loads(line)
                if d["decision"] == "KEEP" and d["board"] in scope:
                    keeps.append(d)
    unknown = exclude - {str(d["id"]) for d in keeps}
    if unknown:
        raise ValueError(f"excluded ids are not KEEP postings of this run in scope: {sorted(unknown)}")
    postings = [{"board": d["board"], "id": str(d["id"]), "title": d["title"],
                 "location": d["location_raw"], "decision_score": d["score"]}
                for d in keeps if str(d["id"]) not in exclude]
    postings.sort(key=lambda p: (p["board"], p["id"]))
    return {"scope": scope, "run_id": run_dir.name, "expiry": expiry, "postings": postings}


def attention_order(postings):
    """Section 11: descending decision score, then board, then posting id."""
    return sorted(postings, key=lambda p: (-(p["decision_score"] or 0), p["board"], str(p["id"])))


# ---------- Approval predicate (sections 4, 5, 7) ----------

def _parse_time(value, name, reasons):
    """Aware datetime, or None with a reason. Naive times are refused: their zone is a guess."""
    try:
        t = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        reasons.append(f"{name} is not an ISO-8601 timestamp: {value!r}")
        return None
    if t.tzinfo is None:
        reasons.append(f"{name} has no time zone: {value!r}")
        return None
    return t


def check_approval(proposal, record, now, memory_version_now, liveness_verified, newest_ids):
    """Return {"verdict": one of VERDICTS, "reasons": [...]}.

    Every check runs and every reason that applies is listed. Verdict:
      no record                                    -> NOT_YET
      recorded NO / SOMEONE_ELSE / NOT_YET         -> returned as recorded
      recorded APPROVED and every check passes     -> APPROVED
      anything else                                -> NOT_YET (the approval does not count)
    """
    reasons = []
    fp = fingerprint(proposal)
    now_t = _parse_time(now, "now", reasons)

    # Proposal-level: expiry of the proposal itself.
    p_exp = _parse_time(proposal.get("expiry"), "proposal expiry", reasons)
    if p_exp and now_t and now_t >= p_exp:
        reasons.append(f"proposal expired at {proposal['expiry']}")

    # Proposal-level: liveness (section 8: absence of mismatches is not verification).
    if not liveness_verified:
        reasons.append("source-level liveness not verified")

    recorded = None
    if record is None:
        reasons.append("no approval record")
    else:
        missing = [k for k in REQUIRED_RECORD_FIELDS if record.get(k) in (None, "")]
        if missing:
            reasons.append(f"approval record missing fields: {', '.join(missing)}")
        recorded = record.get("verdict")
        if recorded is not None and recorded not in VERDICTS:
            reasons.append(f"unknown verdict {recorded!r}")
            recorded = None

        if "fingerprint" in record and record["fingerprint"] != fp:
            reasons.append(f"fingerprint mismatch: record {record['fingerprint']!r} != proposal {fp}")
        if "scope" in record and sorted(record["scope"]) != sorted(proposal["scope"]):
            reasons.append("scope in record does not match proposal")
        if "run_id" in record and record["run_id"] != proposal["run_id"]:
            reasons.append(f"run_id in record {record['run_id']!r} != proposal {proposal['run_id']!r}")

        r_exp = _parse_time(record["expiry"], "record expiry", reasons) if record.get("expiry") else None
        if r_exp and now_t and now_t >= r_exp:
            reasons.append(f"approval expired at {record['expiry']}")
        r_at = _parse_time(record["approved_at"], "approved_at", reasons) if record.get("approved_at") else None
        if r_at and now_t and r_at > now_t:
            reasons.append(f"approved_at {record['approved_at']} is in the future")
        if r_at and p_exp and r_at >= p_exp:
            reasons.append("approval was recorded after the proposal expired")

        if "memory_version" in record and record["memory_version"] != memory_version_now:
            reasons.append(f"memory version changed: approved at {record['memory_version']!r}, "
                           f"now {memory_version_now!r}")

        approver = record.get("approver")
        if isinstance(approver, str) and approver.strip().lower() in NOT_APPROVERS:
            reasons.append(f"approver {approver!r} cannot approve (APPROVAL.md section 4)")

    # Posting-level: present in the newest response from its board.
    newest = {(b, str(i)) for b, i in newest_ids}
    absent = [f"{p['board']}:{p['id']}" for p in proposal["postings"]
              if (p["board"], str(p["id"])) not in newest]
    if absent:
        reasons.append(f"postings absent from newest board response: {', '.join(absent)}")

    if recorded in ("NO", "SOMEONE_ELSE", "NOT_YET"):
        return {"verdict": recorded, "reasons": [f"recorded verdict {recorded}"] + reasons}
    if recorded == "APPROVED" and not reasons:
        return {"verdict": "APPROVED", "reasons": []}
    return {"verdict": "NOT_YET", "reasons": reasons}
