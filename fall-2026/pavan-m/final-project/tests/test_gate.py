"""Human gate (CONTRACT.md section 6)."""
import pytest
from citeline.gate import review_reasons, render_card, card_hash, decide, GateError

LOG = ["GET /orders 200", "GET /orders 504 upstream timeout", "db: query took 31000 ms"]


def run(cause, lines, passed=True, broken=False):
    if broken:
        return {"answer": None, "contract_broken": True, "check": None}
    return {"answer": {"cause": cause, "cited_lines": lines, "reason": "r"}, "contract_broken": False,
            "check": {"passed": passed}}


def test_three_agreeing_passing_runs_need_no_review():
    assert review_reasons([run("db_slow", [3])] * 3) == []


def test_disagreement_goes_to_review():
    assert review_reasons([run("db_slow", [3]), run("db_slow", [3]), run("dependency_failure", [2])])


def test_abstention_goes_to_review():
    assert review_reasons([run("insufficient_evidence", [])] * 3)


def test_checker_failure_goes_to_review():
    assert review_reasons([run("db_slow", [3]), run("db_slow", [3], passed=False), run("db_slow", [3])])


def test_broken_contract_goes_to_review():
    assert review_reasons([run("db_slow", [3]), run(None, None, broken=True), run("db_slow", [3])])


def test_card_prints_the_cited_log_lines():
    card = render_card("inc-01", [run("db_slow", [3])], LOG)
    assert "db: query took 31000 ms" in card and "inc-01" in card


def test_decision_is_bound_to_the_card_seen():
    card = render_card("inc-01", [run("db_slow", [3])], LOG)
    rec = decide("inc-01", "approve", "pavan", card_hash(card), card)
    assert rec["card_sha256"] == card_hash(card) and rec["decision"] == "approve"
    assert len(rec["card_sha256"]) == 64


def test_decision_on_a_changed_card_is_rejected():
    seen = render_card("inc-01", [run("db_slow", [3])], LOG)
    changed = render_card("inc-01", [run("dependency_failure", [2])], LOG)
    with pytest.raises(GateError):
        decide("inc-01", "approve", "pavan", card_hash(seen), changed)


def test_unknown_decision_is_rejected():
    card = render_card("inc-01", [run("db_slow", [3])], LOG)
    with pytest.raises(GateError):
        decide("inc-01", "maybe", "pavan", card_hash(card), card)
