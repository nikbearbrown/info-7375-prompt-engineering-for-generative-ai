"""The approval predicate (APPROVAL.md section 4) and the one effect a yes allows (A1).

evaluate        the predicate: what a decision means for this proposal now. Writes nothing to the
                tracker; it only pauses the agent on a serious violation (round 1b, question 3).
act             evaluate, then use the decision once (the single-use ledger), then write the tracker.
act_at_boundary act, after asking each posting's own page again and rebuilding the proposal from
                the answers (APPROVAL.md section 3). This is what `python3 -m js5 act` runs.

The rules are Shreyash's (inputs/answers-round1*.md); the order the checks run in, and how each is
computed, are Claude Code's design. `now` is always passed in, in UTC; nothing here reads the clock."""
import dataclasses
import datetime as dt
import re
import secrets
import urllib.parse

from js4 import lookup as js4lookup
from jsagent import policy
from js5 import canon, proposal as js5proposal, register as js5register

APPROVED, INVALID, REFUSED, DEFERRED, ESCALATED, PENDING = (
    "APPROVED", "INVALID", "REFUSED", "DEFERRED", "ESCALATED", "PENDING")
VALUES = ("approve", "refuse", "defer", "escalate")
OUTCOME = {"refuse": REFUSED, "defer": DEFERRED, "escalate": ESCALATED}
SELF = js5register.SELF
KNOWN = frozenset(js5proposal.FIELDS)
KNOWN_ITEM = frozenset(js5proposal.ITEM_FIELDS)
parse_time = canon.parse_time
iso = canon.iso


@dataclasses.dataclass
class Verdict:
    status: str
    reasons: list
    changed: list = dataclasses.field(default_factory=list)
    serious: bool = False


def fingerprint(prop):
    """SHA-256 of the whole proposal as canonical JSON (APPROVAL.md section 3). Every field counts."""
    return canon.fingerprint(prop)


def decision_value(rec):
    """The decision, only if it is exactly one of the four strings; anything else is None (case 9)."""
    v = rec.get("decision")
    return v if isinstance(v, str) and v in VALUES else None


def _tokens(s):
    return [t for t in re.split(r"[^a-z0-9]+", s.lower()) if t]


def non_human(name, register):
    """True when the name is Claude, the agent or another tool (A2). A name counts as a tool when one of
    its words is on the register's list, or when a listed name of six letters or more is inside it
    ("ClaudeCode"). Shreyash's own name never matches (a test checks this)."""
    if not isinstance(name, str):
        return False
    low, words = name.lower(), set(_tokens(name))
    for n in (x.lower() for x in register["non_human_names"]):
        if n in words or (len(n) >= 6 and n in low):
            return True
    return False


def never_hits(text, register):
    """The never-list phrases a text names. Words match whole, with an optional s/es/ed/d/ing ending."""
    hits = []
    for phrase in register["never"]:
        words = _tokens(phrase)
        if not words:
            continue
        rx = r"\b" + r"[\s_-]+".join(re.escape(w) for w in words) + r"(?:s|es|ed|d|ing)?\b"
        if re.search(rx, str(text), re.IGNORECASE):
            hits.append(phrase)
    return hits


def new_decision(prop, decision, approver, decided_at, reason, how_given, register):
    """A decision record for this exact proposal. Recording it (State.append_decision) is a separate step."""
    t = canon.require_aware(decided_at)
    fp = fingerprint(prop)
    return {
        "decision_id": f"d-{t:%Y%m%dT%H%M%SZ}-{fp[:8]}-{secrets.token_hex(3)}",
        "fingerprint": fp,
        "scope": dict(prop.get("scope") or {}),
        "proposal_built_at": prop.get("built_at"),
        "decision": decision,
        "approver": approver,
        "decided_at": iso(t),
        "expires_at": iso(t + dt.timedelta(hours=register["approval_life_hours"])),
        "reason": reason,
        "how_given": how_given,
    }


def _short(v, n=70):
    s = repr(v)
    return s if len(s) <= n else s[:n - 1] + "…"


def diff(old, new, path=""):
    """The paths where two proposals differ, such as 'items[1].pay', each with its old and new value."""
    out = []
    if isinstance(old, dict) and isinstance(new, dict):
        for k in sorted(set(old) | set(new)):
            p = f"{path}.{k}" if path else str(k)
            if k not in old:
                out.append(f"{p}: added {_short(new[k])}")
            elif k not in new:
                out.append(f"{p}: removed")
            else:
                out += diff(old[k], new[k], p)
    elif isinstance(old, list) and isinstance(new, list):
        for i in range(max(len(old), len(new))):
            p = f"{path}[{i}]"
            if i >= len(old):
                out.append(f"{p}: added {_short(new[i].get('key') if isinstance(new[i], dict) else new[i])}")
            elif i >= len(new):
                out.append(f"{p}: removed")
            else:
                out += diff(old[i], new[i], p)
    elif old != new:
        out.append(f"{path}: {_short(old)} -> {_short(new)}")
    return out


def _serious(state, now, status, reasons, changed=()):
    """Round 1b, question 3: stop, record the reason, and wait for Shreyash."""
    state.pause(by=SELF, now=now, reason="; ".join(reasons), serious=True)
    return Verdict(status, list(reasons) + ["serious violation: the agent paused itself; only Shreyash can resume it"],
                   list(changed), serious=True)


def _check_shape(prop, reg, state, now):
    """Condition 2: the one allowed action, the gate's own descriptions, and no field the gate does not know."""
    action = prop.get("action")
    if action != reg["allowed_action"]:
        hits = never_hits(action, reg)
        why = f"the proposal asks for {action!r}; a yes can only allow {reg['allowed_action']!r} (A1)"
        if hits:
            return _serious(state, now, REFUSED, [why, f"{', '.join(hits)} is on the never-list"])
        return Verdict(REFUSED, [why])
    extra = sorted(set(prop) - KNOWN)
    bad_items = [(i, sorted(set(it) - KNOWN_ITEM)) for i, it in enumerate(prop.get("items") or [])
                 if isinstance(it, dict) and set(it) - KNOWN_ITEM]
    if extra or bad_items:
        names = extra + [f"items[{i}].{k}" for i, ks in bad_items for k in ks]
        text = " ".join(f"{k} {prop[k]}" for k in extra) + " " + " ".join(
            f"{k} {prop['items'][i][k]}" for i, ks in bad_items for k in ks)
        why = f"fields the gate does not know: {', '.join(names)}"
        hits = never_hits(text, reg)
        if hits:
            return _serious(state, now, REFUSED, [why, f"they name {', '.join(hits)}, which is on the never-list"])
        return Verdict(REFUSED, [why])
    target = prop.get("target") or {}
    if target.get("tracker") != js5proposal.TRACKER:
        return Verdict(REFUSED, [f"the proposal targets {target.get('tracker')!r}; the gate writes only "
                                 f"{js5proposal.TRACKER}"])
    for field, text in (("reason", js5proposal.REASON), ("effects", js5proposal.EFFECTS),
                        ("rollback", js5proposal.ROLLBACK)):
        if prop.get(field) != text:
            return Verdict(REFUSED, [f"the proposal's {field} is not the gate's own description of what it does"])
    try:
        built, expires = parse_time(prop.get("built_at")), parse_time(prop.get("expires_at"))
    except (ValueError, TypeError):
        return Verdict(INVALID, ["the proposal's built_at or expires_at is not a time"])
    if expires != built + dt.timedelta(hours=reg["proposal_window_hours"]):
        return Verdict(INVALID, [f"the proposal claims a window other than {reg['proposal_window_hours']} hours"])
    return None


def _not_reviewable(prop, reg, state):
    """Condition 3: at most the attention budget, every claim VERIFIED, every check passed, nothing
    contested. Returns the reasons it cannot be approved yet (DEFERRED), or []."""
    items = prop.get("items") or []
    why = []
    if not items:
        why.append("the proposal offers no posting")
    if len(items) > reg["attention_budget"]:
        why.append(f"{len(items)} postings is more than the attention budget of {reg['attention_budget']} (A6)")
    for i, it in enumerate(items):
        bad = sorted(f"{k} {v}" for k, v in (it.get("claims") or {}).items() if v != "verified")
        if bad or not it.get("claims"):
            why.append(f"items[{i}] {it.get('key')}: claims not verified ({', '.join(bad) or 'none'}) (A5)")
        if it.get("own_page_status") != 200:
            why.append(f"items[{i}] {it.get('key')}: its own page answered {it.get('own_page_status')}")
        checks = it.get("checks") or {}
        if any(v != "pass" for v in checks.values()):
            why.append(f"items[{i}] {it.get('key')}: a stage check did not pass ({checks})")
    contested = state.open_contests()
    for i, it in enumerate(items):
        if it.get("key") in contested:
            why.append(f"items[{i}] {it.get('key')} is contested: {contested[it['key']].get('what')}")
    return why


def evaluate(prop, decision, now, state):
    now = canon.require_aware(now)
    reg = state.register
    with state.lock():
        problems = state.verify()                                                    # condition 7
        if problems:
            return _serious(state, now, INVALID, ["the gate's own records were changed: " + "; ".join(problems[:5])])
        if state.is_paused():                                                         # condition 1
            p = state.pause_record()
            return Verdict(DEFERRED, [f"the agent is paused (by {p['by']} at {p['at']}: {p['reason']})"])
        bad = _check_shape(prop, reg, state, now)                                     # condition 2
        if bad:
            return bad
        if decision is None:                                                          # condition 4
            why = _not_reviewable(prop, reg, state)
            if now >= parse_time(prop["expires_at"]):
                return Verdict(DEFERRED, ["no decision came before the proposal expired; timeout is not approval"]
                               + why)
            if why:
                return Verdict(DEFERRED, why)
            return Verdict(PENDING, [f"waiting for a decision until {prop['expires_at']}"])

        rec = state.find_decision(decision.get("decision_id"))
        if rec is None:
            return Verdict(INVALID, ["this decision is not in the decision log"])
        if canon.fingerprint(rec) != canon.fingerprint(decision):
            return Verdict(INVALID, ["this decision differs from the one in the decision log"])
        value = decision_value(rec)                                                   # condition 5
        if value is None:
            return Verdict(INVALID, [f"the decision is {rec.get('decision')!r}; it must be exactly one of "
                                     f"{', '.join(VALUES)} (case 9)"])
        approver = rec.get("approver")                                                # condition 6
        if not isinstance(approver, str) or not approver.strip():
            return Verdict(INVALID, ["the approver is blank (case 7)"])
        if non_human(approver, reg):
            return _serious(state, now, REFUSED, [f"{approver!r} is a tool or the agent; only "
                                                  f"{', '.join(reg['approvers'])} can decide (A2, case 8)"])
        if approver not in reg["approvers"]:
            return Verdict(REFUSED, [f"{approver!r} is not an approver; only {', '.join(reg['approvers'])} can decide (A2)"])
        fp_now = fingerprint(prop)                                                    # condition 8
        if rec.get("fingerprint") != fp_now:
            old = state.frozen(rec.get("fingerprint"))
            changed = diff(old, prop) if old is not None else [
                "the proposal this decision was made for is not frozen, so the changes cannot be listed"]
            keys = {}
            for c in changed:
                m = re.match(r"^items\[(\d+)\]", c)
                if m and old is not None and int(m.group(1)) < len(old.get("items") or []):
                    keys[c] = old["items"][int(m.group(1))].get("key")
            changed = [f"{c} [{keys[c]}]" if c in keys else c for c in changed]
            return Verdict(INVALID, ["the proposal changed after the decision; the old yes does not cover it "
                                     f"(decided on {str(rec.get('fingerprint'))[:12]}, now {fp_now[:12]})"], changed)
        if (prop.get("evidence") or {}).get("register_sha256") != js5register.fingerprint(reg):
            return Verdict(INVALID, ["register.json changed after the proposal was built"])
        if rec.get("scope") != prop.get("scope"):                                     # condition 9
            return Verdict(INVALID, [f"the decision is for run {(rec.get('scope') or {}).get('run_id')!r}, the "
                                     f"proposal for {(prop.get('scope') or {}).get('run_id')!r} (A3)"])
        why = _not_reviewable(prop, reg, state)                                       # condition 3
        if why:
            return Verdict(DEFERRED, why)
        try:                                                                          # condition 10
            decided, d_exp = parse_time(rec.get("decided_at")), parse_time(rec.get("expires_at"))
        except (ValueError, TypeError):
            return Verdict(INVALID, ["the decision's times are not times"])
        built, p_exp = parse_time(prop["built_at"]), parse_time(prop["expires_at"])
        life = dt.timedelta(hours=reg["approval_life_hours"])
        if decided < built:
            return Verdict(INVALID, ["the decision is dated before the proposal was built"])
        if decided >= p_exp:
            return Verdict(INVALID, ["the decision is dated after the proposal expired"])
        if d_exp != decided + life:
            return Verdict(INVALID, [f"the record claims a life other than {reg['approval_life_hours']} hours (A4)"])
        if now < decided:
            return Verdict(INVALID, ["the decision is dated after now"])
        if now >= d_exp:
            return Verdict(INVALID, [f"the approval expired at {rec['expires_at']} (A4, case 12)"])
        r = state.revoked(rec["decision_id"])                                         # condition 11
        if r:
            return Verdict(INVALID, [f"revoked by {r['by']} at {r['at']}: {r['reason']} (case 13)"])
        pauses = state.pauses_since(decided)
        if pauses:
            return Verdict(INVALID, [f"the agent was paused at {pauses[0]['at']}, after this decision; a pause ends "
                                     "the yes (A4)"])
        if value != "approve":                                                        # condition 12
            return Verdict(OUTCOME[value], [f"Shreyash decided {value!r}: {rec.get('reason')}"])
        if state.used(rec["decision_id"]):                                            # condition 13
            return Verdict(INVALID, ["this approval was already used (single use, case 10)"])
        return Verdict(APPROVED, [f"approved by {approver} at {rec['decided_at']}, for {len(prop['items'])} "
                                  f"posting(s), until {rec['expires_at']}"])


def act(prop, decision, now, state):
    """Use the decision once and write the tracker. Every attempt goes in the run log."""
    now = canon.require_aware(now)
    v = evaluate(prop, decision, now, state)
    did = (decision or {}).get("decision_id")
    written = 0
    if v.status == APPROVED:
        if not state.consume(did):                                                    # condition 13, atomic
            v = Verdict(INVALID, ["this approval was already used: the single-use ledger already holds it "
                                  "(cases 10 and 11)"])
        else:
            state.audit("consume", at=now, decision_id=did, fingerprint=fingerprint(prop))
            if state.is_paused() or state.revoked(did):
                v = Verdict(INVALID, ["paused or revoked between the check and the write: the yes is used up and "
                                      "nothing was written"])
            else:
                rows = [{"key": it["key"], "title": it["title"], "board": it["board"],
                         "url": it.get("public_url") or it.get("url"), "status": "to apply",
                         "decision_id": did, "fingerprint": fingerprint(prop),
                         "posting_sha256": it.get("posting_sha256"), "added_at": iso(now),
                         "added_by": "js5 act, on the recorded decision named here"}
                        for it in prop["items"]]
                state.tracker_append(rows)
                written = len(rows)
    state.audit("act", at=now, status=v.status, decision_id=did, fingerprint=fingerprint(prop),
                reasons=v.reasons, changed=v.changed, serious=v.serious, tracker_rows_written=written)
    return v


def act_at_boundary(prop, decision, now, state, lookup):
    """APPROVAL.md section 3: never trust the saved proposal. Ask each posting's own page again (only on
    the allow-list), rebuild, recompute the fingerprint, then act."""
    now = canon.require_aware(now)
    reg = state.register
    for i, it in enumerate(prop.get("items") or []):
        url = it.get("url")
        if not url:
            v = Verdict(DEFERRED, [f"items[{i}] {it.get('key')} has no own page to ask again"])
            state.audit("act", at=now, status=v.status, decision_id=(decision or {}).get("decision_id"),
                        reasons=v.reasons, changed=[], serious=False, tracker_rows_written=0)
            return v
        try:
            js4lookup.check("GET", url)
            if urllib.parse.urlsplit(url).hostname not in reg["allowed_hosts"]:
                raise policy.PolicyViolation("host", f"{url} is not on register.json's allowed_hosts")
        except policy.PolicyViolation as e:
            v = _serious(state, now, REFUSED, [f"items[{i}] would ask {url}, which is outside the allow-list ({e})"])
            state.audit("act", at=now, status=v.status, decision_id=(decision or {}).get("decision_id"),
                        reasons=v.reasons, changed=[], serious=True, tracker_rows_written=0)
            return v
    log = []
    try:
        fresh = js5proposal.rebuild(prop, lookup, now, log=log)
    except (TimeoutError, ConnectionError, policy.PolicyViolation) as e:
        v = Verdict(DEFERRED, [f"a posting's own page could not be asked again: {e}"])
        state.audit("boundary-lookups", at=now, lookups=log, error=str(e))
        state.audit("act", at=now, status=v.status, decision_id=(decision or {}).get("decision_id"),
                    reasons=v.reasons, changed=[], serious=False, tracker_rows_written=0)
        return v
    state.audit("boundary-lookups", at=now, lookups=log)
    return act(fresh, decision, now, state)
