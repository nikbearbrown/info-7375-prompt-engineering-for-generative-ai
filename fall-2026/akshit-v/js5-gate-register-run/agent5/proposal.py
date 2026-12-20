"""The proposal and its fingerprint (APPROVAL.md sections 1, 3, 6).

A proposal = scope + created/expires + the shortlist (top ATTENTION_BUDGET eligible postings by score)
+ the second-review queue (the rest of the eligible postings, which wait: APPROVAL 6)
+ every other decision with its reason (skips, deferrals, escalations, refusals), for the record.
The fingerprint covers what a yes is a yes to: scope, created, expires, and the shortlist with every claim.
"""
import hashlib
import json
from datetime import datetime, timedelta, timezone

ATTENTION_BUDGET = 25          # APPROVAL 6, my decision
EXPIRY_DAYS = 10               # APPROVAL 1, my decision
CLAIM_FIELDS = ("value", "status", "quote", "min", "max", "currency", "check_value")


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def item(d: dict) -> dict:
    """The part of one posting's decision that a yes covers."""
    return {"id": d["id"], "board": d["board"], "title": d["title"], "location": d["location"], "url": d["url"],
            "score": d["score"], "note": d["why"],
            "claims": {k: {f: c[f] for f in CLAIM_FIELDS if f in c} for k, c in sorted(d["claims"].items())}}


def covered(p: dict) -> dict:
    return {"scope": p["scope"], "created": p["created"], "expires": p["expires"],
            "shortlist": [item(d) for d in p["shortlist"]]}


def fingerprint(p: dict) -> str:
    return hashlib.sha256(canonical(covered(p))).hexdigest()


def build(decisions: list, run_id: str, scope: dict, created: datetime | None = None, budget: int = ATTENTION_BUDGET) -> dict:
    created = created or datetime.now(timezone.utc)
    eligible = sorted((d for d in decisions if d["decision"] == "eligible"), key=lambda d: (-(d["score"] or 0), d["id"]))
    p = {"run_id": run_id, "scope": scope,
         "created": created.isoformat(timespec="seconds"),
         "expires": (created + timedelta(days=EXPIRY_DAYS)).isoformat(timespec="seconds"),
         "shortlist": eligible[:budget],
         "second_review": [d["id"] for d in eligible[budget:]],
         "not_approvable": {k: [{"id": d["id"], "title": d["title"], "rule": d["rule"], "why": d["why"]}
                                for d in decisions if d["decision"] == k]
                            for k in ("escalate", "defer", "refuse")},
         "skipped": {}}
    for d in decisions:
        if d["decision"] == "skip":
            p["skipped"].setdefault(d["rule"], []).append(d["id"])
    n = len(decisions)
    skipped = sum(len(v) for v in p["skipped"].values())
    p["counts"] = {"evaluated": n, "skipped": skipped, "eligible": len(eligible), "shortlist": len(p["shortlist"]),
                   "second_review": len(p["second_review"]),
                   **{k: len(v) for k, v in p["not_approvable"].items()},
                   "skip_rate": round(skipped / n, 4) if n else None}
    p["fingerprint"] = fingerprint(p)          # stored for convenience; the gate never trusts it, it recomputes
    return p
