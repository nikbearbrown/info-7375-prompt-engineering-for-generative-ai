"""APPROVAL.md as code: the proposal, its fingerprint, the attention budget, and the approval predicate.

Nothing here reads the network. Time is always passed in (aware UTC datetimes), never read inside a check.
The only effect is `apply_decision` writing approved/shortlist-<run_id>.json, once per decision_id.
"""

import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

APPROVER = "Riya Kapadnis"           # APPROVAL.md §3 rule 2: the only person who can approve
EXPIRY = timedelta(hours=24)         # §1: my decision
BUDGET = 10                          # §6: items one review can honestly cover (an assumption until measured)
RECHECK_MAX_AGE = timedelta(minutes=10)  # v1.1, FINDINGS F9: a re-check older than this at the write does not count
DECISIONS = ("approve", "refuse", "defer")
ITEM_VERDICTS = ("keep", "drop", "defer", "escalate")
ITEM_FIELDS = ("board", "id", "title", "location", "url", "score", "content_sha256")


class GateError(ValueError):
    pass


# ---------- time ----------

def iso(dt):
    if dt.tzinfo is None:
        raise GateError("naive datetime: every gate time must carry a zone (UTC)")
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(s):
    if not isinstance(s, str) or not s.endswith("Z"):
        raise GateError(f"time {s!r} is not UTC ISO-8601 ending in Z")
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


# ---------- fingerprint ----------

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fingerprint(proposal):
    """SHA-256 of the WHOLE proposal (every field). Content identity only: not a signature, not proof of review."""
    if not isinstance(proposal, dict) or not proposal.get("items") and not proposal.get("deferred"):
        raise GateError("a proposal needs items")
    return hashlib.sha256(canonical(proposal)).hexdigest()


def item_key(item):
    return f"{item['board']}|{item['id']}"


def item_fingerprint(item):
    return hashlib.sha256(canonical(item)).hexdigest()


# ---------- the proposal ----------

def queue(kept):
    """§6: top BUDGET by score (ties: board, then id) are reviewed; the rest are deferred, not approved, not dropped."""
    order = sorted(kept, key=lambda r: (-r["score"], r["board"], str(r["id"])))
    return order[:BUDGET], order[BUDGET:]


def make_proposal(run_id, scope, kept, held, created_at):
    review, deferred = queue(kept)
    return {
        "run_id": run_id,
        "scope": scope,                                   # boards, date, filter version + sha256
        "items": [{k: r[k] for k in ITEM_FIELDS} for r in review],
        "deferred": [{k: r[k] for k in ITEM_FIELDS} for r in deferred],
        "held_for_ogs": [{k: r[k] for k in ITEM_FIELDS} for r in held],
        "budget": BUDGET,
        "created_at": iso(created_at),
        "expires_at": iso(created_at + EXPIRY),
    }


def current_view(proposal, recheck):
    """The proposal as it is NOW: each item's content_sha256 replaced by what the re-check saw (None if not listed).

    If nothing changed this equals the frozen proposal byte for byte, so the fingerprints match. Only the reviewed
    `items` are re-checked: deferred and held items are written nowhere by this decision, so a change in one of them
    waits for the review that covers it.
    """
    seen = recheck["items"]
    now = json.loads(json.dumps(proposal))
    for it in now["items"]:
        got = seen.get(item_key(it))
        it["content_sha256"] = got["content_sha256"] if got and got["status"] == "listed" else None
    return now


def changed_items(proposal, recheck):
    out = []
    for it in proposal["items"]:
        got = recheck["items"].get(item_key(it))
        if not got or got["status"] != "listed":
            out.append({"key": item_key(it), "title": it["title"], "change": f"not live: {got and got['status']}"})
        elif got["content_sha256"] != it["content_sha256"]:
            out.append({"key": item_key(it), "title": it["title"], "change": "text changed",
                        "was": it["content_sha256"][:12], "now": got["content_sha256"][:12]})
    return out


# ---------- the predicate ----------

def check(proposal, decision, recheck, now, revoked=(), used_dir=None):
    """Return {'outcome': approve|refuse|defer, 'reasons': [...], 'changed': [...]} for ONE bounded write attempt.

    approve only if every APPROVAL.md §3 rule holds. Silence, a missing record, or anything malformed is a refusal.
    """
    reasons, changed = [], []

    def refuse(why):
        reasons.append(why)

    if not isinstance(decision, dict):
        return {"outcome": "refuse", "reasons": ["no decision record (silence is not approval)"], "changed": []}
    d = decision.get("decision")
    if d not in DECISIONS:
        return {"outcome": "refuse", "reasons": [f"decision {d!r} is not exactly one of {DECISIONS}"], "changed": []}
    if d == "refuse":
        return {"outcome": "refuse", "reasons": ["Riya refused"], "changed": []}
    if d == "defer":
        return {"outcome": "defer", "reasons": ["Riya deferred"], "changed": []}

    # d == "approve": every rule below must hold
    if decision.get("approver") != APPROVER:                                     # rule 2
        refuse(f"approver {decision.get('approver')!r} is not {APPROVER!r}")
    fp = fingerprint(proposal)
    if decision.get("fingerprint") != fp:                                        # rule 3, against the frozen proposal
        refuse("decision fingerprint does not match this proposal")
    verdicts = decision.get("items")
    if not isinstance(verdicts, dict):
        refuse("no item verdicts")
        verdicts = {}
    keys = [item_key(i) for i in proposal["items"]]
    if len(keys) > proposal.get("budget", BUDGET) or len(keys) > BUDGET:         # rule 4: attention budget
        refuse(f"{len(keys)} items in one review is over the budget of {BUDGET}")
    for k in keys:
        if verdicts.get(k) not in ITEM_VERDICTS:
            refuse(f"no verdict for {k}")
    for k, v in verdicts.items():
        if k not in keys and v == "keep":
            refuse(f"'keep' for {k}, which was not in this review (deferred or unknown)")
    try:
        expires, decided = parse_time(proposal["expires_at"]), parse_time(decision.get("decided_at"))
        if not now < expires:                                                    # rule 5 (strict: at the deadline = expired)
            refuse(f"expired at {proposal['expires_at']}")
        if not decided < expires:
            refuse("decided after expiry")
    except GateError as e:
        refuse(str(e))
    if decision.get("decision_id") in set(revoked):                              # rule 6
        refuse(f"decision {decision.get('decision_id')} was revoked")
    if used_dir is not None and (Path(used_dir) / str(decision.get("decision_id"))).exists():  # rule 7 (early view)
        refuse(f"decision {decision.get('decision_id')} was already used")
    if not decision.get("decision_id"):
        refuse("no decision_id")
    # rule 8 + rule 3 at the effect boundary: a fresh re-check, then a fresh fingerprint of the proposal as it is now
    if not isinstance(recheck, dict) or recheck.get("proposal_fingerprint") != fp:
        refuse("no re-check for this proposal")
    else:
        try:
            at = parse_time(recheck["checked_at"])
            if not (parse_time(proposal["created_at"]) <= at < parse_time(proposal["expires_at"]) and at <= now):
                refuse(f"re-check at {recheck['checked_at']} is outside the 24 hours")
            # v1.1 (review finding #1, FINDINGS F9): the re-check must be LIVE (except inside a SEEDED run), taken
            # AFTER the decision, and at most RECHECK_MAX_AGE old at the write. The caller can no longer pick an old one.
            if recheck.get("mode") != "live" and "SEEDED" not in proposal["run_id"]:
                refuse(f"re-check is not live ({recheck.get('mode')!r})")
            if at < parse_time(decision.get("decided_at")):
                refuse(f"re-check at {recheck['checked_at']} is older than the decision")
            if now - at > RECHECK_MAX_AGE:
                refuse(f"re-check at {recheck['checked_at']} is more than {RECHECK_MAX_AGE} old at the write")
        except GateError as e:
            refuse(str(e))
        changed = [c for c in changed_items(proposal, recheck) if verdicts.get(c["key"]) == "keep"]
        if fingerprint(current_view(proposal, recheck)) != decision.get("fingerprint"):
            moved = changed_items(proposal, recheck)
            refuse("fingerprint at write time differs from the approved one: "
                   + ", ".join(f"{c['key']} ({c['change']})" for c in moved))
            changed = moved
    return {"outcome": "refuse" if reasons else "approve", "reasons": reasons, "changed": changed}


def apply_decision(proposal, decision, recheck, now, state_dir, revoked=()):
    """The ONLY effect. Check, then consume the decision_id atomically, then write the keep items once."""
    state = Path(state_dir)
    used = state / "used"
    used.mkdir(parents=True, exist_ok=True)
    res = check(proposal, decision, recheck, now, revoked, used)
    res["decision_id"] = decision.get("decision_id") if isinstance(decision, dict) else None
    res["checked_at"] = iso(now)
    if res["outcome"] != "approve":
        return res
    try:  # rule 7: check-and-mark in ONE step (O_EXCL); a second writer with the same id fails here
        fd = os.open(used / decision["decision_id"], os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        res.update(outcome="refuse", reasons=[f"decision {decision['decision_id']} was already used"])
        return res
    with os.fdopen(fd, "w") as f:
        f.write(iso(now) + "\n")
    keep = [i for i in proposal["items"] if decision["items"].get(item_key(i)) == "keep"]
    held = [i for i in proposal["items"] if decision["items"].get(item_key(i)) == "escalate"]
    out = state / "approved" / f"shortlist-{proposal['run_id']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"run_id": proposal["run_id"], "fingerprint": decision["fingerprint"],
                               "decision_id": decision["decision_id"], "approver": decision["approver"],
                               "written_at": iso(now), "apply_later": keep,
                               "held_for_ogs": held + proposal["held_for_ogs"],
                               "note": "Arya applies by hand. The agent never applies, emails, messages, or logs in."},
                              indent=1, ensure_ascii=False) + "\n")
    res["written"] = str(out.relative_to(state))
    res["kept"] = len(keep)
    return res
