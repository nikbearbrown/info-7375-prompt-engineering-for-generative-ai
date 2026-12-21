"""The human gate (GATE §5, R26): Isaac's yes counts only for the exact cards he saw.

Why a fingerprint and not "the run folder": a card can change after Isaac looked (a re-run, a hand
edit, a bug). The approval stores the SHA-256 of the cards that were shown, and every later check
recomputes it from the cards on disk, so a changed card cannot ride on an old yes. Ideas taken
from JS5's gate (fall-2026/hsuan-t/js5-gate-register-run/gate/), plus the two holes its reviewer
found: an approval dated in the future (refused here) and one that never expires (24 hours here).

No code path says yes by itself: record() writes "approve" only when a person typed it, and with
nobody to ask the answer is "defer".

Per card (Isaac, 2026-12-20): one answer for a whole list could not say "card 3 yes, card 5 no",
which he found when he tried the agent on his own résumé. Each card now has its own decision and
its own hash; the whole-list fingerprint is still saved, so the record shows which list was shown.
"""

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta

CARD_KEYS = ("board", "posting_id", "title", "location", "url", "label", "reason", "quotes", "text_sha256")
DECISIONS = ("approve", "refuse", "defer")
CLEARS = "Isaac"                    # GATE §5 "Who": the only person who clears the gate
MAX_AGE = timedelta(hours=24)       # the list is daily; an older yes says nothing about today's boards


@dataclass(frozen=True)
class GateResult:
    outcome: str        # "approve" | "refuse" | "defer" | "escalate"
    reason: str
    # (board, posting_id) -> "approve" | "refuse" | "defer": what happens to each card. Empty when
    # the cards or the approval cannot be read (escalate): then nothing may move.
    per_card: dict = field(default_factory=dict)


def fingerprint(cards: list[dict]) -> str:
    """Sorted keys, no extra spaces, cards sorted by (board, posting id), one per line: the same
    cards always give the same hash, in any order, and any changed field gives another."""
    lines = [json.dumps(c, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
             for c in sorted(cards, key=lambda c: (str(c.get("board")), str(c.get("posting_id"))))]
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def card_hash(card: dict) -> str:
    """One card's own fingerprint, so a yes for card 3 survives an edit to card 5 but not to card 3."""
    return fingerprint([card])


def _key(card: dict) -> tuple:
    return (str(card.get("board")), str(card.get("posting_id")))


def _unreadable_cards(cards) -> str | None:
    if not isinstance(cards, list):
        return "the cards are not a list"
    for c in cards:
        if not isinstance(c, dict) or any(k not in c for k in CARD_KEYS):
            return "a card is missing a field"
    return None


def _parse_time(value) -> datetime | None:
    """Only an ISO time with a time zone counts: a time without a zone can't be compared with now
    safely, and a word like "yesterday" is not a time."""
    if not isinstance(value, str):
        return None
    try:
        t = datetime.fromisoformat(value)
    except ValueError:
        return None
    return t if t.tzinfo is not None else None


def _overall(per_card: dict) -> str:
    """One word for the exit code (EXIT map unchanged): approve if any card was approved, else
    refuse if any was refused, else defer."""
    values = set(per_card.values())
    return "approve" if "approve" in values else "refuse" if "refuse" in values else "defer"


def check(approval: dict | None, cards: list[dict], now: datetime) -> GateResult:
    """GATE §5 outcomes, per card. Order: unreadable -> escalate (stop and ask, nothing moves); then
    every way the whole answer stops counting (not Isaac, dated in the future, older than 24 h) ->
    nothing is approved; then each card: its recorded decision holds only if the card is unchanged,
    otherwise it falls back to defer. A card nobody answered is deferred."""
    bad = _unreadable_cards(cards)
    if bad:
        return GateResult("escalate", f"cannot read the cards: {bad}")
    deferred_all = {_key(c): "defer" for c in cards}
    if approval is None:
        return GateResult("defer", "no approval yet", deferred_all)
    if not isinstance(approval, dict):
        return GateResult("escalate", "the approval is not a JSON object")
    who, at, entries = approval.get("cleared_by"), _parse_time(approval.get("at")), approval.get("per_card")
    if (not isinstance(who, str) or at is None or not isinstance(entries, list)
            or any(not isinstance(e, dict) or e.get("decision") not in DECISIONS or not isinstance(e.get("card_sha256"), str)
                   for e in entries)):
        return GateResult("escalate", "the approval is missing a field or has one it cannot read "
                                      "(cleared_by, at with a time zone, per_card with decision and card_sha256)")
    if who == "nobody":
        return GateResult("defer", "nobody was at the terminal; every card waits", deferred_all)
    if who != CLEARS:
        return GateResult("refuse", f"cleared_by is {who!r}; only {CLEARS} clears the gate", deferred_all)
    if at > now:
        return GateResult("refuse", f"the approval time {at.isoformat()} is in the future", deferred_all)
    if now - at > MAX_AGE:
        return GateResult("refuse", f"the approval is older than 24 hours ({at.isoformat()})", deferred_all)
    given = {(str(e.get("board")), str(e.get("posting_id"))): e for e in entries}
    per_card, changed = {}, []
    for c in cards:
        e = given.get(_key(c))
        if e is None:
            per_card[_key(c)] = "defer"                   # added after the answer: never seen by Isaac
        elif e["card_sha256"] != card_hash(c):
            per_card[_key(c)] = "defer"                   # changed after the answer: the old yes / no does not hold
            changed.append(c["posting_id"])
        else:
            per_card[_key(c)] = e["decision"]
    n = {d: list(per_card.values()).count(d) for d in DECISIONS}
    reason = f"{who} at {at.isoformat()}: approved {n['approve']}, refused {n['refuse']}, deferred {n['defer']}"
    if changed:
        reason += f"; cards changed since the answer, now deferred: {', '.join(changed)}"
    return GateResult(_overall(per_card), reason, per_card)


def parse_numbers(text: str, count: int, allow_all: bool) -> set[int] | None:
    """Card numbers from what the person typed ("1,3 7", "all", "" = none). None = cannot be read
    (not a number, out of range), so the caller asks again instead of guessing."""
    text = (text or "").strip().lower()
    if not text:
        return set()
    if allow_all and text == "all":
        return set(range(1, count + 1))
    picked = set()
    for part in text.replace(",", " ").split():
        if not part.isdigit() or not 1 <= int(part) <= count:
            return None
        picked.add(int(part))
    return picked


def _ask_numbers(ask_person, question: str, count: int, allow_all: bool, taken: set[int]) -> set[int]:
    """Ask once, and once more if the answer cannot be read or names a card already taken by the
    other question. Still unclear -> none: nothing unclear counts as an answer, least of all a yes."""
    for _ in range(2):
        picked = parse_numbers(ask_person(question) or "", count, allow_all)
        if picked is not None and not (picked & taken):
            return picked
    return set()


def record(cards: list[dict], ask_person, now: datetime) -> dict:
    """Ask the person which cards to approve and which to refuse (by number, as shown in the list);
    every other card is deferred. Each decision is bound to that card's hash, and the whole-list
    fingerprint is kept too. ask_person(question) -> text; None means nobody can be asked (a
    script, a test, no terminal), which defers every card, never a yes."""
    fp = fingerprint(cards)
    approve, refuse = set(), set()
    if ask_person is not None:
        n = len(cards)
        approve = _ask_numbers(ask_person, f"{n} cards, fingerprint {fp[:12]}... "
                                           "Approve which cards? (numbers like 1,3,7, or all; empty = none)",
                               n, True, set())
        refuse = _ask_numbers(ask_person, "Refuse which cards? (numbers; empty = none; the rest are deferred)",
                              n, False, approve)
    per_card = [{"board": c["board"], "posting_id": c["posting_id"], "card_sha256": card_hash(c),
                 "decision": "approve" if i in approve else "refuse" if i in refuse else "defer"}
                for i, c in enumerate(cards, start=1)]
    # cleared_by is CLEARS because only Isaac runs the gate command (GATE §5); the terminal cannot
    # prove who typed (a written limit in the sign-off "Not checked").
    return {"decision": _overall({(e["board"], e["posting_id"]): e["decision"] for e in per_card}),
            "fingerprint": fp, "cleared_by": CLEARS if ask_person else "nobody",
            "at": now.isoformat(), "cards": len(cards), "per_card": per_card}
