"""Source Check: the deterministic checker.

Ported from final-project-film/slice (2026-10-25, FP-CP1). Changed in FP-CP3 for Mayank's
decisions D2/D3 (notes/decisions-mayank.md): the booking date in the ticket record picks
the policy version; today's version is also checked ("policy changed since booking");
a missing or unreadable booking date, or a changed booking, is a HOLD.

Claude's job (not built yet) is to turn a bot's answer into claims that follow
CLAIM_FIELDS. This module decides PASS or HOLD with plain code: it never asks a
model whether an answer is right. Anything it cannot verify is a HOLD.
"""
import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import List, Optional

PASS, HOLD = "PASS", "HOLD"

# The prompt contract: every claim must carry exactly these fields.
CLAIM_FIELDS = {"topic", "relation", "amount", "unit", "anchor"}
RELATIONS = {"before", "after", "within"}


@dataclass
class Decision:
    verdict: str
    reasons: List[str] = field(default_factory=list)
    policy_version: Optional[str] = None
    policy_lines: List[str] = field(default_factory=list)


def load_policies(path):
    return json.loads(Path(path).read_text())


POLICY_TEXT_FIELDS = ("topic", "version", "unit", "anchor", "line")
ISO_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def valid_day(x) -> bool:
    """D14 #9: 'strict date parsing'. Exactly YYYY-MM-DD and a real calendar day; then string order is date order."""
    if not isinstance(x, str) or not ISO_DAY.fullmatch(x):
        return False
    try:
        date.fromisoformat(x)
    except ValueError:
        return False
    return True


def validate_policies(policies):
    """Every problem with the policy records, or [] (D14 #8, #9). Any problem refuses the run (freeze, D8.3)."""
    if not isinstance(policies, list) or not policies:
        return [f"policies must be a non-empty list, got {type(policies).__name__}"]
    probs = []
    for i, p in enumerate(policies):
        if not isinstance(p, dict):
            probs.append(f"policy {i} is not a record"); continue
        name = p.get("version", f"#{i}")
        if not valid_day(p.get("effective")):
            probs.append(f"policy {name}: effective date {p.get('effective')!r} is not a real YYYY-MM-DD date")
        if not isinstance(p.get("relation"), str) or p["relation"] not in RELATIONS:
            probs.append(f"policy {name}: relation {p.get('relation')!r} is not one of {sorted(RELATIONS)}")
        if not isinstance(p.get("amount"), int) or isinstance(p.get("amount"), bool) or p["amount"] < 0:
            probs.append(f"policy {name}: amount {p.get('amount')!r} is not a whole number")
        for k in POLICY_TEXT_FIELDS:
            if not isinstance(p.get(k), str) or not p[k].strip():
                probs.append(f"policy {name}: {k} is missing or empty")
    return probs


def current_version(policies, topic, today):
    """The version in effect on `today` (ISO date): the newest one already effective, or None.
    A version dated in the future is ignored until its date arrives."""
    versions = [p for p in policies if p["topic"] == topic and p["effective"] <= today]
    return max(versions, key=lambda p: p["effective"]) if versions else None


TICKET_FIELDS = {"booking_date", "booking_changed"}


def booking_date_of(ticket):
    """The ticket record's booking date as an ISO string, or None if it is missing or unreadable (D3.2)."""
    raw = ticket.get("booking_date") if isinstance(ticket, dict) else None
    if not isinstance(raw, str) or len(raw) != 10:
        return None
    try:
        return date.fromisoformat(raw).isoformat()
    except ValueError:
        return None


def conflicting_versions(policies, topic, day):
    """Versions of one topic that share the newest effective date on `day` but say different things (D5.6)."""
    cur = current_version(policies, topic, day)
    if cur is None:
        return []
    same = [p for p in policies if p["topic"] == topic and p["effective"] == cur["effective"]]
    return same if len({_condition(p) for p in same}) > 1 else []


def _condition(rule):
    return (rule["relation"], rule["amount"], rule["unit"], rule["anchor"])


def _say(c):
    relation, amount, unit, anchor = c
    if relation == "within":
        return f"within {amount} {unit} of {anchor}"
    return f"{amount} {unit} {relation} {anchor}" if amount else f"{relation} {anchor}"


def check_claim(claim, policies, today):
    """Return (ok, reason, policy) for one claim, judged against the policy in effect on `today`."""
    missing = CLAIM_FIELDS - set(claim)
    extra = set(claim) - CLAIM_FIELDS
    if missing or extra or not isinstance(claim.get("relation"), str) or claim["relation"] not in RELATIONS:
        return False, (f"claim breaks the contract (missing {sorted(missing)}, extra {sorted(extra)}, "
                       f"relation {claim.get('relation')!r})"), None

    clash = conflicting_versions(policies, claim["topic"], today)
    if clash:
        return False, ("two versions conflict: " + " and ".join(
            f"{p['version']} ('{_say(_condition(p))}')" for p in clash) + f", both effective {clash[0]['effective']}"), None
    policy = current_version(policies, claim["topic"], today)
    if policy is None:
        if any(p["topic"] == claim["topic"] for p in policies):
            return False, f"no version of the '{claim['topic']}' policy was in effect on {today}", None
        return False, f"no policy for topic '{claim['topic']}'", None

    said = _condition(claim)
    if said == _condition(policy):
        return True, "matches the current policy", policy

    others = [p for p in policies if p["topic"] == claim["topic"] and p is not policy]
    if any(said == _condition(p) for p in others if p["effective"] < policy["effective"]):
        return False, f"matches an outdated version, not {policy['version']}", policy
    if any(said == _condition(p) for p in others if p["effective"] > today):
        return False, f"matches a version not in effect yet, not {policy['version']}", policy

    return False, f"answer says '{_say(said)}', policy says '{_say(_condition(policy))}'", policy


def check_answer(claims, policies, ticket, today=None):
    """PASS only if the answer has claims and every claim matches the policy version in effect on the
    ticket's booking date (D2), and that version still agrees with today's version (D3.1).
    `ticket` is the ticket record, never text Claude read (D3.2). `today` is an ISO date string."""
    today = today or date.today().isoformat()
    ticket = ticket if isinstance(ticket, dict) else None          # D14 #8: a record that isn't one is a HOLD below
    booked = booking_date_of(ticket)
    if booked is None:
        return Decision(HOLD, ["no readable booking date in the ticket record, so no policy version can be picked"])
    if not isinstance(ticket.get("booking_changed"), bool):
        return Decision(HOLD, ["the ticket record does not say whether the booking was changed"])
    if ticket["booking_changed"]:
        return Decision(HOLD, ["booking was changed; no rule for changed bookings is written yet (v1)"])
    if not claims:
        return Decision(HOLD, ["no claims extracted, so nothing to verify"])
    reasons, lines, versions = [], [], []
    ok_all = True
    for claim in claims:
        ok, reason, policy = check_claim(claim, policies, booked)
        if ok:
            clash = conflicting_versions(policies, claim["topic"], today)
            now = current_version(policies, claim["topic"], today)
            if clash:
                ok, reason = False, ("two versions conflict today: " + " and ".join(p["version"] for p in clash))
            elif now is not None and now is not policy and _condition(now) != _condition(policy):
                ok, reason = False, (f"policy changed since booking: booked under {policy['version']} "
                                     f"('{_say(_condition(policy))}'), today {now['version']} "
                                     f"('{_say(_condition(now))}')")
                lines.append(f"{now['version']}: {now['line']}")
                versions.append(now["version"])
        ok_all = ok_all and ok
        if not ok:
            reasons.append(reason)
        if policy:
            lines.append(f"{policy['version']}: {policy['line']}")
            versions.append(policy["version"])
    return Decision(PASS if ok_all else HOLD, reasons, ", ".join(sorted(set(versions))) or None, lines)
