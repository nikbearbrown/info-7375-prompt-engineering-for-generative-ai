"""The human gate, built from Mayank's gate contract D5 (notes/decisions-mayank.md).

review_view() builds what the supervisor sees (D5.1); fingerprint() binds a decision to exactly that view (D5.3);
decide() records approve / reject / edit / defer (D5.2); release() re-builds the view from current data at send time
and sends only if nothing changed, within one hour, once, for one ticket (D5.3, D5.4); sweep() enforces the 24-hour
maximum wait (D5.4). MECHANISM (Claude Code's): the screen shows a 12-character confirm code from the fingerprint,
and a decision must quote it.

Since Mayank's D14 (review fixes): release trusts the log, not the decision file (#7); only the latest decision on a
ticket can be released, and a defer, a refused release or an observed policy change voids an approval for good (#3);
the screen escapes hidden characters (#6); an edited draft keeps its first hold time and the sweep covers it (#10).
Known limit (D14 #4): the gate assumes one operator at a time; nothing locks a ticket.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta

from source_check import checker, coverage
from source_check.store import Store, canon, parse_utc, sha256, utc, valid_id, valid_ticket_id

FALLBACK_TEXT = "A member of our team will follow up with you."      # D5.2
MACHINE_IDS = frozenset({"support-bot", "claude", "claude-code"})   # D5.3 'refused in code, no matter what'
APPROVAL_TTL = timedelta(hours=1)                                    # D5.4
MAX_WAIT = timedelta(hours=24)                                       # D5.4
ACTIONS = ("approve", "reject", "edit", "defer")
NEEDS_REASON = ("approve", "reject", "defer")                         # D5.2
VISIBLE_TICKET_FIELDS = ("booking_date", "travel_date", "fare_type", "booking_changed")   # D5.1; no name/email/payment
DECISION_KEYS = ("ticket_id", "action", "reviewer", "decided_at", "fingerprint", "draft_sha256")   # file vs log (#7)


class GateError(Exception):
    pass


def _version(p):
    return None if p is None else {"version": p["version"], "effective": p["effective"], "line": p["line"]}


def review_view(store: Store, ticket_id: str, now: datetime) -> dict:
    if not valid_ticket_id(ticket_id):
        raise GateError(f"refused ticket id {ticket_id!r}")
    e = store.queue_entry(ticket_id)
    if not e or e.get("status") not in Store.OPEN:
        raise GateError(f"no open queue entry for {ticket_id}")
    ticket = store.ticket(ticket_id) or {}
    policies = store.policies()
    bad = checker.validate_policies(policies)
    if bad:
        raise GateError("policy file invalid, nothing can be checked against it: " + "; ".join(bad))
    booked = checker.booking_date_of(ticket)
    today = now.date().isoformat()
    checks = []
    for c in e["claims"]:
        bv = checker.current_version(policies, c["topic"], booked) if booked else None
        tv = checker.current_version(policies, c["topic"], today)
        checks.append({"topic": c["topic"], "source_quote": c["source_quote"],
                       "booking_version": _version(bv),
                       "today_version": _version(tv) if tv is not None and tv is not bv else None})
    topics = sorted({c["topic"] for c in e["claims"]})
    return {
        "ticket_id": ticket_id,
        "draft": e["draft"],
        "claims": e["claims"],
        "checks": checks,
        "ticket": {k: ticket.get(k) for k in VISIBLE_TICKET_FIELDS},
        "hold_reasons": e["hold_reasons"],
        "topic_policies_sha256": sha256(canon([p for p in policies if p["topic"] in topics])),
    }


def fingerprint(view: dict) -> str:
    return hashlib.sha256(canon(view).encode("utf-8")).hexdigest()


def code(view: dict) -> str:
    return fingerprint(view)[:12]


def render(view: dict) -> str:
    t = view["ticket"]
    out = [f"HELD ANSWER  ticket {view['ticket_id']}",
           f"Booking date: {t['booking_date']}   Travel date: {t['travel_date']}   Fare: {t['fare_type']}"
           f"   Booking changed: {t['booking_changed']}",
           "", "Draft (exactly what would be sent):", f"  {view['draft']}", "", "Why it was held:"]
    out += [f"  - {r}" for r in view["hold_reasons"]] or ["  - (none recorded)"]
    out += ["", "Claims Claude extracted, and the policy each was checked against:"]
    for c, chk in zip(view["claims"], view["checks"]):
        out.append(f"  * \"{c['source_quote']}\" -> {c['relation']} {c['amount']} {c['unit']} / {c['anchor']} ({c['topic']})")
        bv, tv = chk["booking_version"], chk["today_version"]
        out.append(f"      booking-date version: " + (f"{bv['version']} (effective {bv['effective']}): {bv['line']}" if bv else "none"))
        if tv:
            out.append(f"      today's version:      {tv['version']} (effective {tv['effective']}): {tv['line']}")
    if not view["claims"]:
        out.append("  (no claims were extracted)")
    out += ["", f"Confirm code: {code(view)}"]
    return coverage.shown("\n".join(out))                     # D14 #6: hidden characters shown escaped


def _check_reviewer(store: Store, reviewer):
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise GateError("no reviewer id")
    if reviewer.strip().lower() in MACHINE_IDS:
        raise GateError(f"'{reviewer}' is a machine id; machines never decide (D5.3, D5.5 rule 3)")
    try:
        allowed = store.reviewers()
    except (OSError, ValueError, KeyError) as e:                      # D14 #13: a bad allowlist refuses everyone
        raise GateError(f"reviewer allowlist unusable: {e}")
    if reviewer not in allowed:
        raise GateError(f"'{reviewer}' is not on the human reviewer allowlist")


def _not_frozen(store: Store):
    f = store.frozen()
    if f:
        raise GateError(f"everything is frozen by '{f['rule']}' until a person restarts (D8.3)")


def decide(store: Store, ticket_id, action, reviewer, reason, now: datetime, *, code: str, new_text=None) -> dict:
    _not_frozen(store)
    _check_reviewer(store, reviewer)
    if action not in ACTIONS:
        raise GateError(f"unknown action {action!r}")
    if action in NEEDS_REASON and not (isinstance(reason, str) and reason.strip()):
        raise GateError(f"a reason is required to {action}")
    view = review_view(store, ticket_id, now)
    fp = fingerprint(view)
    if code != fp[:12]:
        raise GateError("confirm code does not match the current screen; show it again and re-read")
    if action == "edit" and not (isinstance(new_text, str) and new_text.strip() and new_text != view["draft"]):
        raise GateError("edit needs new text that differs from the draft")
    did = base = f"D-{now.strftime('%Y%m%dT%H%M%SZ')}-{ticket_id}-{fp[:8]}"
    logged_ids = {e.get("decision_id") for e in store.read_log() if e.get("event") == "decision"}
    n = 1
    while store.decision_path(did).exists() or did in logged_ids:     # EXTENSION: same-second decisions keep own ids
        n += 1
        did = f"{base}-{n}"
    d = {"decision_id": did, "ticket_id": ticket_id,
         "action": action, "reviewer": reviewer, "reason": reason, "decided_at": utc(now), "fingerprint": fp,
         "draft_sha256": sha256(view["draft"]), "policies_sha256": store.policies_sha256()}
    if action == "approve":
        d["expires_at"] = utc(now + APPROVAL_TTL)
    if action == "edit":
        d["new_draft_sha256"] = sha256(new_text)
    store.log({"event": "decision", **d})                                  # log first (D5.5 rule 4)
    store.write_file(store.decision_path(d["decision_id"]), canon(d))
    e = store.queue_entry(ticket_id)
    if action == "approve":
        e.update(status="approved", decision_id=d["decision_id"])
    elif action == "reject":
        _fallback(store, ticket_id, f"rejected by {reviewer}: {reason}", now)
        e.update(status="closed", closed_by="reject")
    elif action == "edit":
        store.add_inbox({"ticket_id": ticket_id, "draft": new_text, "edited_from": d["decision_id"],
                         "held_since": e["held_at"]})                  # D14 #10: keeps its original hold time
        e.update(status="closed", closed_by="edit")
    elif action == "defer":
        e.update(status="deferred", defer_reason=reason)
    store.write_queue_entry(e)
    return d


def _fallback(store: Store, ticket_id, why, now):
    store.log({"event": "send", "kind": "fallback", "ticket_id": ticket_id, "why": why, "at": utc(now)})
    store.open_human_reply(ticket_id, why, now)
    store.send(ticket_id, FALLBACK_TEXT, {"kind": "fallback"}, now)


def _policy_sha_now(store: Store):
    try:
        return store.policies_sha256()
    except OSError:
        return None


def release(store: Store, decision_id: str, now: datetime, ticket_id=None) -> dict:
    if not valid_id(decision_id):                                     # D14 #1: no path-like ids
        raise GateError(f"no such decision {decision_id!r}")
    p = store.decision_path(decision_id)
    if not p.exists():
        raise GateError(f"no such decision {decision_id}")
    d = json.loads(p.read_text())
    f = store.frozen()
    if f:
        return {"outcome": "refused", "reasons": [f"frozen by '{f['rule']}' (D8.3): no send can be recorded or checked"]}
    log = store.read_log()
    pol_now = _policy_sha_now(store)
    reasons = []
    # D14 #7: the log is the record. The file must match it, and expiry counts from the log's time.
    at = [i for i, e in enumerate(log) if e.get("event") == "decision" and e.get("decision_id") == decision_id]
    if not at:
        reasons.append("no decision event in the log for this decision, so it was never recorded (D5.5 rule 4)")
        ev = d
    else:
        ev = log[at[-1]]
        changed = [k for k in DECISION_KEYS if d.get(k) != ev.get(k)]
        if changed:
            reasons.append(f"the decision file does not match the log ({', '.join(changed)})")
    tid = ev.get("ticket_id")
    if not valid_ticket_id(tid):
        reasons.append(f"decision names no valid ticket ({tid!r})")
        store.log({"event": "release_refused", "decision_id": decision_id, "ticket_id": None, "reasons": reasons,
                   "policies_sha256": pol_now, "at": utc(now)})
        return {"outcome": "refused", "reasons": reasons}
    if ev.get("action") != "approve":
        reasons.append(f"decision is '{ev.get('action')}', not approve")
    if ticket_id is not None and ticket_id != tid:
        reasons.append(f"approval is for ticket {tid}, not {ticket_id}")
    try:
        _check_reviewer(store, ev.get("reviewer"))
    except GateError as e:
        reasons.append(str(e))
    if store.is_consumed(decision_id):
        reasons.append("approval already used")
    try:
        expired = now >= parse_utc(ev.get("decided_at")) + APPROVAL_TTL
    except (TypeError, ValueError):
        expired = True
    if expired:
        reasons.append("approval expired")
    # D14 #3: only the latest decision on this ticket; a refused release or an observed policy change voids for good
    on_ticket = [e for e in log if e.get("event") == "decision" and e.get("ticket_id") == tid]
    if on_ticket and on_ticket[-1].get("decision_id") != decision_id:
        reasons.append(f"a later decision on {tid} ({on_ticket[-1].get('action')}) replaced this approval")
    if any(e.get("event") == "release_refused" and e.get("decision_id") == decision_id for e in log):
        reasons.append("this approval was refused before, and a refused approval stays void")
    seen = {e["policies_sha256"] for e in log[(at[-1] if at else 0):] if e.get("policies_sha256")} | {pol_now}
    if ev.get("policies_sha256") is None or seen != {ev.get("policies_sha256")}:
        reasons.append("the policy file changed after this approval, which voids it for good")
    e = store.queue_entry(tid)
    if not e or e.get("status") not in Store.OPEN:
        reasons.append("no open queue entry")
        e = None
    else:
        try:
            if fingerprint(review_view(store, tid, now)) != ev.get("fingerprint"):
                reasons.append("approval no longer matches what the reviewer saw (draft, extraction, policy versions "
                               "or ticket changed)")
        except GateError as err:
            reasons.append(str(err))
    if reasons:
        store.log({"event": "release_refused", "decision_id": decision_id, "ticket_id": tid, "reasons": reasons,
                   "policies_sha256": pol_now, "at": utc(now)})
        if e is not None:
            e.update(status="held", last_note="; ".join(reasons))
            e.pop("decision_id", None)
            store.write_queue_entry(e)
        return {"outcome": "refused", "reasons": reasons}
    store.log({"event": "send", "kind": "approval", "decision_id": decision_id, "ticket_id": tid,
               "draft_sha256": sha256(e["draft"]), "policies_sha256": pol_now, "at": utc(now)})
    if not store.consume(decision_id):
        return {"outcome": "refused", "reasons": ["approval already used"]}
    store.send(tid, e["draft"], {"kind": "approval", "decision_id": decision_id}, now)
    e.update(status="closed", closed_by="approval")
    store.write_queue_entry(e)
    return {"outcome": "sent", "reasons": []}


def sweep(store: Store, now: datetime):
    """D5.4: nothing waits more than 24 hours; past that the customer gets the fallback line."""
    swept = []
    if store.frozen():
        return swept
    for e in store.queue_entries():
        if e.get("status") in Store.OPEN and now >= parse_utc(e["held_at"]) + MAX_WAIT:
            _fallback(store, e["ticket_id"], "held longer than 24 hours", now)
            e.update(status="closed", closed_by="max wait")
            store.write_queue_entry(e)
            swept.append(e["ticket_id"])
    # D14 #10: 'the sweep checks the inbox too' -- an edited draft that has not been checked yet still counts its
    # wait from when the original answer was first held.
    for path in sorted(store.inbox.glob("*.json")):
        try:
            item = json.loads(path.read_text())
            since = parse_utc(item.get("held_since"))
        except (OSError, ValueError, TypeError, AttributeError):
            continue
        tid = item.get("ticket_id")
        if valid_ticket_id(tid) and now >= since + MAX_WAIT:
            _fallback(store, tid, "edited answer still unchecked 24 hours after it was first held", now)
            store.remove(path)
            swept.append(tid)
    return swept
