"""Loop recovery for ungrounded numbers (docs/final-project/controlled-failure.md). Offline."""

from __future__ import annotations

from types import SimpleNamespace as NS

from reminx_agent import loop
from reminx_agent.loop import Agent

from .fakes import FakeAPI, compare_response, json_response
from .test_loop import FakeClaude, text, tool_use, usage

M = "claude-haiku-5-5"


def resp(content, stop="end_turn"):
    return NS(content=content, stop_reason=stop, usage=usage(), model=M)


def api():
    return FakeAPI(lambda req: json_response(compare_response()))


COMPARE = resp([tool_use("t1", "compare_routes", {"corridor": "US-MX", "amount": "100"})], "tool_use")


def test_grounded_answer_needs_no_repair():
    claude = FakeClaude([COMPARE, resp([text("Rank 1 gives 1,958.37 MXN.")])])
    ans = Agent(claude, api().client(), M).ask("Send $100 to Mexico?")
    assert ans.grounding.status == "ok" and ans.passes == 2
    assert ans.text == "Rank 1 gives 1,958.37 MXN."


def test_follow_up_may_reuse_numbers_from_an_earlier_tool_result():
    claude = FakeClaude([COMPARE, resp([text("Rank 1 gives 1,958.37 MXN.")]),
                         resp([text("Yes, 1,958.37 MXN is the top amount.")])])
    agent = Agent(claude, api().client(), M)
    agent.ask("Send $100 to Mexico?")
    ans = agent.ask("Is that the top amount?")
    assert ans.grounding.status == "ok" and ans.passes == 1


def test_no_repair_without_time_left_then_warning(monkeypatch):
    t = iter([0.0, 0.0, 50.0, 50.0, 50.0])  # start, pass 1, pass 2 ... : 10 s left at the check
    claude = FakeClaude([COMPARE, resp([text("You save 12.34 USD.")])])
    ans = Agent(claude, api().client(), M, clock=lambda: next(t)).ask("Send $100 to Mexico?")
    assert ans.grounding.status == "warning" and not ans.grounding.repaired
    assert ans.text.endswith("[Check: these numbers are not in the Reminx data and may be wrong: 12.34. "
                             "Do not rely on them.]")
    assert len(claude.requests) == 2


def test_no_repair_at_the_pass_limit(monkeypatch):
    monkeypatch.setattr(loop, "MAX_PASSES", 2)
    claude = FakeClaude([COMPARE, resp([text("You save 12.34 USD.")])])
    ans = Agent(claude, api().client(), M).ask("Send $100 to Mexico?")
    assert ans.grounding.status == "warning" and ans.passes == 2


def test_repair_request_is_not_counted_as_user_numbers():
    # The repair request quotes the bad numbers; they must not become "known" for the second check.
    claude = FakeClaude([COMPARE, resp([text("You save 12.34 USD.")]), resp([text("You save 12.34 USD.")])])
    ans = Agent(claude, api().client(), M).ask("Send $100 to Mexico?")
    assert ans.grounding.status == "warning" and ans.grounding.final == ["12.34"]
    repair = claude.requests[2]["messages"][-1]["content"][0]["text"]
    assert repair.startswith("[Reminx check, not from the user]") and "12.34" in repair


def test_check_off_shows_answer_unchanged():
    claude = FakeClaude([COMPARE, resp([text("You save 12.34 USD.")])])
    ans = Agent(claude, api().client(), M, ground_check=False).ask("Send $100 to Mexico?")
    assert ans.text == "You save 12.34 USD." and ans.grounding.status == "not_checked"
