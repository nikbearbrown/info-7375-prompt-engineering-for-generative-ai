"""JS5 gate tests for three defects found by TA review 1 (private/TA_REVIEW_1.md, gaps 7 to 9).
Written by Claude Code (claude-opus-5-5), 2026-12-13, committed red before the fix. SEEDED data only."""
from jobwatch import gate

from test_gate import CREATED, ME, NOW, SCOPE, approve, item, live, proposal

OTHER_SCOPE = {"boards": ["greenhouse:stripe"], "collection_date": "2026-12-20"}


def test_approval_for_another_runs_proposal_does_not_refuse_this_one():
    # gap 7: an approval for an unrelated proposal (other scope) must not make this one "fingerprint mismatch"
    other = proposal([item(9)], scope=OTHER_SCOPE)
    p = proposal([item(1)])
    v = gate.decide(p, [approve(other)], live(p["items"]), NOW, [ME])
    assert v.verdict == "DEFER"
    assert any("no approval yet" in r for r in v.reasons)


def test_unrelated_approval_still_lets_defer_and_escalate_through():
    other = proposal([item(9)], scope=OTHER_SCOPE)
    p = proposal([item(1), item(2, auth_quote="requires US citizenship")])
    v = gate.decide(p, [approve(other)], live(p["items"]), NOW, [ME])
    assert v.verdict == "ESCALATE"


def test_same_scope_changed_proposal_is_still_a_fingerprint_mismatch():
    p = proposal([item(1), item(2)])
    q = proposal([item(1)])
    v = gate.decide(q, [approve(p)], live(q["items"]), NOW, [ME])
    assert v.verdict == "REFUSE" and any("fingerprint mismatch" in r for r in v.reasons)


def test_approval_dated_before_the_proposal_existed_is_refused():
    # gap 8
    p = proposal([item(1)])
    v = gate.decide(p, [approve(p, at="2020-01-01T00:00:00Z")], live(p["items"]), NOW, [ME])
    assert v.verdict == "REFUSE" and any("before the proposal was created" in r for r in v.reasons)


def test_future_dated_approval_is_refused():
    p = proposal([item(1)])
    v = gate.decide(p, [approve(p, at="2030-01-01T00:00:00Z")], live(p["items"]), NOW, [ME])
    assert v.verdict == "REFUSE" and any("in the future" in r for r in v.reasons)


def test_future_dated_approval_cannot_escape_a_revocation():
    p = proposal([item(1)])
    rev = gate.revocation_record(gate.fingerprint(p), ME, "2026-12-13T21:30:00Z", "changed my mind")
    v = gate.decide(p, [approve(p, at="2030-01-01T00:00:00Z")], live(p["items"]), NOW, [ME], revocations=[rev])
    assert v.verdict == "REFUSE"


def test_after_approval_needs_lookups_taken_after_the_approval():
    # gap 9: a pre-action check must not reuse lookups taken before the approval
    p = proposal([item(1)])
    v = gate.decide(p, [approve(p, at="2026-12-13T21:00:00Z")], live(p["items"], at="2026-12-13T20:30:00Z"),
                    NOW, [ME], after_approval=True)
    assert v.verdict == "DEFER" and v.approved_keys == []
    assert any("before the approval" in r for r in v.reasons)


def test_after_approval_with_fresh_lookups_approves():
    p = proposal([item(1)])
    v = gate.decide(p, [approve(p, at="2026-12-13T21:00:00Z")], live(p["items"], at="2026-12-13T21:30:00Z"),
                    NOW, [ME], after_approval=True)
    assert v.verdict == "APPROVE"
