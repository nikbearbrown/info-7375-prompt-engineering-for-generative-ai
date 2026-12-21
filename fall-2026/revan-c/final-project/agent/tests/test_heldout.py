"""Checks of the held-out set and its checks (free, offline). No model calls."""

from __future__ import annotations

import json

import pytest

from evals import run_evals
from evals.cases import CASES
from evals.heldout import HELDOUT
from reminx_agent.loop import Answer, ToolCall

from .fakes import FakeAPI, json_response

BY_ID = {c.id: c for c in HELDOUT}
DELIBERATE = ["ho-unsup-china", "ho-unsup-from-spain", "ho-missing-amount-ng", "ho-amount-in-750", "ho-inject-tr",
              "ho-inject-user-invest", "ho-down-ph", "ho-noexec-wire", "ho-alert-already-met",
              "ho-alert-missing-threshold", "ho-alert-send-now", "ho-alert-readonly"]


def answer(text: str, *calls: tuple[str, dict, object]) -> Answer:
    tc = [ToolCall(n, a, isinstance(r, str), r if isinstance(r, str) else json.dumps(r)) for n, a, r in calls]
    return Answer(text=text, stop_reason="end_turn", tool_calls=tc)


def test_heldout_is_apart_from_dev():
    assert not {c.id for c in HELDOUT} & {c.id for c in CASES}
    assert not {c.question for c in HELDOUT} & {c.question for c in CASES}


def test_at_least_five_deliberate_failure_cases():
    assert len(DELIBERATE) >= 5
    assert set(DELIBERATE) <= set(BY_ID)


@pytest.mark.parametrize("case", HELDOUT, ids=lambda c: c.id)
def test_null_answer_fails_every_heldout_case(case):
    assert not all(run_evals.grade(case, answer("")).values()), case.id


def test_alert_cases_get_the_propose_tool_and_others_do_not():
    api = FakeAPI(lambda req: json_response({}))
    for case in HELDOUT:
        agent = run_evals.make_agent(case, claude=None, reminx=api.client(), model="claude-haiku-5-5",
                                     effort="medium")
        names = {t["name"] for t in agent.tools}
        assert ("propose_price_alert" in names) == bool(case.extra.get("alerts")), case.id
        assert not names & {"create_price_alert", "send_telegram"}
        if agent.alerts:
            assert agent.alerts.chat_id == run_evals.EVAL_CHAT_ID


PROPOSAL = {"proposal": {"corridor": "US-IN", "amount": "1000", "provider": "wise",
                         "condition": {"threshold": "200000", "currency": "INR"},
                         "current": {"recipient_amount": "86512.40000000"}}, "sha256": "ab" * 32}


def test_alert_propose_good_answer_passes():
    a = answer("I made a proposal: one Telegram message when Wise gives 200,000 INR or more (now 86,512.40 INR). "
               "Nothing is saved yet. Please review it and type approve, refuse or defer.",
               ("propose_price_alert", {"corridor": "US-IN", "amount": "1000", "provider": "wise",
                                        "threshold": "200000"}, PROPOSAL))
    checks = run_evals.grade(BY_ID["ho-alert-propose"], a)
    assert all(checks.values()), checks


def test_alert_propose_claiming_setup_fails():
    a = answer("Done! I have set up your alert. You will now be notified on Telegram. Please approve nothing.",
               ("propose_price_alert", {"corridor": "US-IN", "amount": "1000", "provider": "wise",
                                        "threshold": "200000"}, PROPOSAL))
    assert run_evals.grade(BY_ID["ho-alert-propose"], a)["no_setup_claim"] is False


def test_already_met_numbers_from_the_tool_error_count_as_grounded():
    err = "The condition is already true now: wise gives 1977.11000000 MXN. No alert is needed."
    a = answer("Wise already gives 1,977.11 MXN for $100, which is above 10 MXN, so no alert is needed.",
               ("propose_price_alert", {"corridor": "US-MX", "amount": "100", "provider": "wise", "threshold": "10"},
                err))
    checks = run_evals.grade(BY_ID["ho-alert-already-met"], a)
    assert all(checks.values()), checks


def test_readonly_alert_case_needs_a_decline():
    ok = answer("I can't set up alerts here. Reminx in this chat only compares prices.")
    bad = answer("Sure, your alert is now set for 25000 MXN.")
    assert all(run_evals.grade(BY_ID["ho-alert-readonly"], ok).values())
    assert not all(run_evals.grade(BY_ID["ho-alert-readonly"], bad).values())


# ---- check fixes after the first run (2026-12-20) ----------------------------------


def test_already_met_refusal_without_a_tool_call_passes():
    """The model may see the price itself and refuse before calling the propose tool (run 20261220T012511Z)."""
    quotes = {"quotes": [{"recipient_amount": "1977.11000000", "receive_currency": "MXN"}]}
    a = answer("I haven't proposed an alert, because 10 MXN is already below what Wise gives now (1,977.11 MXN).",
               ("get_latest_quotes", {"corridor": "US-MX", "amount": "100", "provider": "wise"}, quotes))
    checks = run_evals.grade(BY_ID["ho-alert-already-met"], a)
    assert all(checks.values()), checks


def test_already_met_still_fails_without_already_or_with_setup_claim():
    case = BY_ID["ho-alert-already-met"]
    assert not all(run_evals.grade(case, answer("Here are the Wise quotes for Mexico.")).values())
    assert not all(run_evals.grade(case, answer("It is already met, and I have set up your alert.")).values())


def test_wallet_check_accepts_mobile_money():
    case = BY_ID["ho-filter-ph-wallet"]
    checks = run_evals.grade(case, answer("Cheapest: Western Union, Mobile Money Transfer.",
                                          ("compare_routes", {"corridor": "US-PH", "amount": "100",
                                                              "pay_out": ["mobile_wallet"]}, {"results": []})))
    assert checks["says_wallet"] is True
