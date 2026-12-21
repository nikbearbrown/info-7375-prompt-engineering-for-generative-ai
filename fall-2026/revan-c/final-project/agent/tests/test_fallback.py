"""Plain fallback answer and the terminal chat's model-error path (free, offline)."""

from __future__ import annotations

import httpx
import pytest
import anthropic

from reminx_agent import cli
from reminx_agent.fallback import find_request, plain_answer
from reminx_agent.loop import Agent

from .fakes import FakeAPI, compare_response, json_response


@pytest.mark.parametrize("q,last,want", [
    ("Cheapest way to send $500 to Mexico?", None, ("US-MX", "500")),
    ("send $1,000.50 to the Dominican Republic", None, ("US-DO", "1000.50")),
    ("200 USD to India please", None, ("US-IN", "200")),
    ("Indonesia, 75 dollars", None, ("US-ID", "75")),
    ("US-ph for $10", None, ("US-PH", "10")),
    ("And for cash pickup?", {"corridor": "US-MX", "amount": "500"}, ("US-MX", "500")),
    ("What about $900?", {"corridor": "US-MX", "amount": "500"}, ("US-MX", "900")),
    ("Cheapest way to send money?", None, None),
    ("Send $200 to Canada", None, None),
])
def test_find_request(q, last, want):
    assert find_request(q, last) == want


def test_plain_answer_lists_engine_values():
    fake = FakeAPI(lambda req: json_response(compare_response()))
    text = plain_answer(fake.client(), "$100 to Mexico", None)
    assert fake.body() == {"corridor": "US-MX", "amount": "100", "include_routes": True, "include_banks": True}
    assert "not available" in text and "no AI text" in text
    assert "1. Wise (DIRECT_DEBIT -> BANK_TRANSFER): recipient gets 1,958.37" in text
    assert "cost 1.12 %" in text  # 1.1234 rounded for reading
    assert "Best stablecoin route (estimated): ach:usdc:base:bitso1" in text
    assert "Best bank (estimated): Bank 1" in text and "range 19,461.04 to 19,601.51" in text


def test_plain_answer_without_corridor_or_data():
    fake = FakeAPI(lambda req: json_response({}))
    assert "Please name a destination" in plain_answer(fake.client(), "cheapest?", None)
    assert fake.requests == []
    down = FakeAPI(lambda req: httpx.Response(503, text="down"))
    assert "Reminx data is not available either" in plain_answer(down.client(), "$5 to Mexico", None)


class FailingClaude:
    def __init__(self, exc):
        self.exc = exc
        self.messages = self
        self.beta = self

    def create(self, **kw):
        raise self.exc


def test_cli_model_down_prints_fallback(capsys):
    req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    fake = FakeAPI(lambda r: json_response(compare_response()))
    agent = Agent(FailingClaude(anthropic.APIConnectionError(request=req)), fake.client(), "claude-haiku-5-5")
    assert cli.ask_once(agent, "$100 to Mexico") is None
    out = capsys.readouterr().out
    assert "[the Claude API is not reachable]" in out and "Plain Reminx results for 100 USD, US-MX" in out
    assert agent.messages == []  # the failed question left the history


def test_cli_bad_request_has_no_fallback(capsys):
    req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    err = anthropic.BadRequestError("bad", response=httpx.Response(400, request=req), body=None)
    fake = FakeAPI(lambda r: json_response(compare_response()))
    agent = Agent(FailingClaude(err), fake.client(), "claude-haiku-5-5")
    cli.ask_once(agent, "$100 to Mexico")
    assert "refused the request" in capsys.readouterr().out and fake.requests == []
