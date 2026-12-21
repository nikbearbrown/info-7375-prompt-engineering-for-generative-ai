"""Contract tests for GATE §5: Isaac's yes counts only for the exact cards he saw.

Why each case: a changed card must not ride on an old yes (R26); a yes expires because postings
change daily; a future-dated yes is refused because JS5's reviewer found one that never expired;
only Isaac clears; no code path may say yes by itself. SEEDED cards. Written before agent/gate.py existed (R36); xfail until F7 made them pass (2026-12-20).
"""

from datetime import datetime, timedelta, timezone

import pytest


NOW = datetime(2026, 12, 20, 13, 0, tzinfo=timezone.utc)


def _cards():
    return [
        {"board": "stripe", "posting_id": "101", "title": "Backend Engineer", "location": "New York, NY",
         "url": "https://stripe.com/jobs/101", "label": "apply", "reason": "all six steps pass",
         "quotes": ["2+ years of experience with Python"], "text_sha256": "a" * 64},
        {"board": "openai", "posting_id": "x-202", "title": "Software Engineer", "location": "San Francisco, United States",
         "url": "https://jobs.ashbyhq.com/openai/x-202", "label": "needs_isaac", "reason": "quote not found: ...",
         "quotes": ["..."], "text_sha256": "b" * 64},
    ]


def _approval(cards, decision="approve", **changes):
    # Per card since 2026-12-20 (Isaac): each card carries its own decision and hash.
    from agent.gate import card_hash, fingerprint
    a = {"decision": decision, "fingerprint": fingerprint(cards), "cleared_by": "Isaac",
         "at": (NOW - timedelta(hours=1)).isoformat(),
         "per_card": [{"board": c["board"], "posting_id": c["posting_id"], "card_sha256": card_hash(c),
                       "decision": decision} for c in cards]}
    a.update(changes)
    return a


def _check(approval, cards, now=NOW):
    from agent.gate import check
    return check(approval, cards, now).outcome


def _per_card(approval, cards, now=NOW):
    from agent.gate import check
    return check(approval, cards, now).per_card


# ---- fingerprint -----------------------------------------------------------------------------

def test_fingerprint_ignores_card_order_but_not_content():
    from agent.gate import fingerprint
    c = _cards()
    assert fingerprint(c) == fingerprint(list(reversed(c)))
    changed = _cards(); changed[0]["title"] = "Backend Engineer II"
    assert fingerprint(changed) != fingerprint(c)
    assert fingerprint(c[:1]) != fingerprint(c)


# ---- outcomes --------------------------------------------------------------------------------

def test_a_matching_fresh_approval_by_isaac_approves():
    c = _cards()
    assert _check(_approval(c), c) == "approve"


def test_one_changed_card_loses_its_yes_and_the_others_keep_theirs():
    # Per card (2026-12-20): before, any change refused the whole list; now only the changed card
    # falls back to defer, so a yes never rides on content Isaac did not see.
    c = _cards()
    a = _approval(c)
    c[1]["label"] = "apply"
    assert _per_card(a, c) == {("stripe", "101"): "approve", ("openai", "x-202"): "defer"}


def test_an_added_card_is_deferred_not_approved():
    c = _cards()
    a = _approval(c)
    c.append(dict(c[0], posting_id="103"))
    assert _per_card(a, c)[("stripe", "103")] == "defer"


def test_an_approval_older_than_24_hours_is_refused():
    c = _cards()
    assert _check(_approval(c, at=(NOW - timedelta(hours=25)).isoformat()), c) == "refuse"


def test_an_approval_dated_in_the_future_is_refused():
    c = _cards()
    assert _check(_approval(c, at=(NOW + timedelta(hours=1)).isoformat()), c) == "refuse"


def test_only_isaac_clears_the_gate():
    c = _cards()
    assert _check(_approval(c, cleared_by="claude"), c) == "refuse"


@pytest.mark.parametrize("decision, outcome", [("refuse", "refuse"), ("defer", "defer")])
def test_isaacs_refuse_and_defer_are_kept(decision, outcome):
    c = _cards()
    assert _check(_approval(c, decision=decision), c) == outcome
    assert set(_per_card(_approval(c, decision=decision), c).values()) == {decision}


def test_no_approval_yet_is_defer():
    assert _check(None, _cards()) == "defer"


def test_an_unreadable_approval_escalates():
    c = _cards()
    assert _check({"decision": "approve"}, c) == "escalate"          # fingerprint, cleared_by, at missing
    assert _check(_approval(c, at="yesterday"), c) == "escalate"


# ---- who writes the approval -----------------------------------------------------------------

def test_with_nobody_to_ask_the_recorded_answer_is_defer():
    from agent.gate import record
    a = record(_cards(), ask_person=None, now=NOW)
    assert a["decision"] == "defer"


def test_the_recorded_fingerprint_is_of_the_cards_shown():
    from agent.gate import fingerprint, record
    c = _cards()
    a = record(c, ask_person=lambda question: "all" if question.startswith("2 cards") else "", now=NOW)
    assert a["fingerprint"] == fingerprint(c) and a["cleared_by"] == "Isaac"
    assert [e["decision"] for e in a["per_card"]] == ["approve", "approve"]


# ---- attention budget ------------------------------------------------------------------------

def test_at_most_20_cards_are_shown_and_the_rest_wait():
    from agent.morning_list import shown
    many = [dict(_cards()[0], posting_id=str(i)) for i in range(25)]
    show, wait = shown(many)
    assert len(show) == 20 and len(wait) == 5
