"""JS5 gate tests for holes found by TA review 2 (private/TA_REVIEW_2.md, code gaps 1-4 and 7).
Written by Claude Code (claude-opus-5-5), 2026-12-13, committed red before the fix. SEEDED data only."""
from jobwatch import gate

from test_gate import CREATED, ME, NOW, SCOPE, approve, item, live, proposal


def test_recorded_verdict_outside_the_four_is_refused():
    p = proposal([item(1)])
    rec = approve(p)
    rec["verdict"] = "YES"
    v = gate.decide(p, [rec], live(p["items"]), NOW, [ME])
    assert v.verdict == "REFUSE" and any("unknown verdict" in r for r in v.reasons)


def test_budget_above_five_is_capped_at_five():
    p = proposal([item(n) for n in range(1, 10)], budget=50)
    v = gate.decide(p, [approve(p)], live(p["items"]), NOW, [ME], budget=50)
    assert v.verdict == "DEFER" and v.approved_keys == []
    assert sum(1 for x in v.items.values() if "over the attention budget (5)" in x["reason"]) == 4


def test_expiry_longer_than_48_hours_is_refused():
    p = proposal([item(1)], expires_at="2030-01-01T00:00:00Z")
    v = gate.decide(p, [approve(p)], live(p["items"]), NOW, [ME])
    assert v.verdict == "REFUSE" and any("more than 48 hours" in r for r in v.reasons)


def test_item_from_a_board_outside_the_scope_is_refused():
    p = proposal([item(1), item(2, key="greenhouse:evilcorp:2002")])
    v = gate.decide(p, [approve(p)], live(p["items"]), NOW, [ME])
    assert v.verdict == "REFUSE" and v.approved_keys == []
    assert any("outside the proposal's scope" in r for r in v.reasons)


def test_item_from_another_run_is_refused():
    scope = {**SCOPE, "source_run": "20261213T000000Z"}
    p = proposal([item(1), item(2, run_id="20261206T190004Z")], scope=scope)
    v = gate.decide(p, [approve(p)], live(p["items"]), NOW, [ME])
    assert v.verdict == "REFUSE" and any("another collection run" in r for r in v.reasons)


def test_lookup_dated_after_now_is_not_trusted():
    p = proposal([item(1)])
    v = gate.decide(p, [approve(p)], live(p["items"], at="2026-12-14T09:00:00Z"), NOW, [ME])
    assert v.verdict == "DEFER" and v.approved_keys == []


def test_malformed_approval_is_refused_not_a_crash():
    p = proposal([item(1)])
    rec = approve(p)
    del rec["at"]
    v = gate.decide(p, [rec], live(p["items"]), NOW, [ME])
    assert v.verdict == "REFUSE" and any("malformed" in r for r in v.reasons)
