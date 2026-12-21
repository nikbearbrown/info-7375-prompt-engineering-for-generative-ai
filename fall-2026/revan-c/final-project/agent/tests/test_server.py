"""Agent service tests: fake Claude client (streaming), fake Go API. Free and offline."""

from __future__ import annotations

import json
import logging
from datetime import date
from types import SimpleNamespace as NS
from typing import Any

import anthropic
import httpx
import pytest
from starlette.testclient import TestClient

from reminx_agent import server
from reminx_agent.server import DailyBudget, create_app

from .fakes import FakeAPI, compare_response, json_response
from .test_loop import resp, text, tool_use, usage

TOKEN = "test-token-not-secret"
H = {"X-Agent-Token": TOKEN, "Content-Type": "application/json"}
STATUS = {"checked_at": "t", "stale_after_hours": 2, "data": []}


class _Stream:
    def __init__(self, response: Any):
        self._r = response

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    @property
    def text_stream(self):
        for b in self._r.content:
            if b.type == "text":
                # Two pieces per text block, like a real stream.
                half = len(b.text) // 2
                yield b.text[:half]
                yield b.text[half:]

    def get_final_message(self):
        return self._r


class StreamClaude:
    """Scripted responses (or exceptions) in order, through messages.stream."""

    def __init__(self, responses: list[Any]):
        self._responses = list(responses)
        self.requests: list[dict[str, Any]] = []
        self.messages = NS(stream=self._stream, create=self._fail)
        self.beta = NS(messages=NS(stream=self._stream, create=self._fail))

    def _fail(self, **kw):
        raise AssertionError("the server must stream")

    def _stream(self, **kw):
        self.requests.append({**kw, "messages": list(kw["messages"])})
        r = self._responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return _Stream(r)


def go_api() -> FakeAPI:
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/v1/compare":
            return json_response(compare_response())
        return json_response(STATUS)
    return FakeAPI(handler)


def make(claude: Any, budget: DailyBudget | None = None, api: FakeAPI | None = None):
    api = api or go_api()
    reminx = server.ReminxClient("https://api.test", transport=httpx.MockTransport(
        lambda r: (api.requests.append(r), api._handler(r))[1]), token=TOKEN)
    app = create_app(token=TOKEN, model="claude-haiku-5-5", budget=budget or DailyBudget(0.50),
                     claude=claude, reminx=reminx)
    return TestClient(app), api


def events(body: str) -> list[tuple[str, dict[str, Any]]]:
    out = []
    for block in body.strip().split("\n\n"):
        lines = [ln for ln in block.split("\n") if not ln.startswith(":")]
        if not lines:
            continue
        kind = lines[0].removeprefix("event: ")
        out.append((kind, json.loads(lines[1].removeprefix("data: "))))
    return out


def chat(client: TestClient, messages: list[dict[str, str]], headers: dict[str, str] = H):
    return client.post("/chat", content=json.dumps({"messages": messages}), headers=headers)


Q = [{"role": "user", "content": "Cheapest way to send $100 to Mexico?"}]


def test_healthz_needs_no_token():
    client, _ = make(StreamClaude([]))
    r = client.get("/healthz")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


@pytest.mark.parametrize("headers", [{"Content-Type": "application/json"},
                                     {"Content-Type": "application/json", "X-Agent-Token": "wrong"}])
def test_token_required(headers):
    claude = StreamClaude([])
    client, _ = make(claude)
    r = chat(client, Q, headers)
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"
    assert claude.requests == []


def test_content_type_and_size():
    client, _ = make(StreamClaude([]))
    assert client.post("/chat", content="{}", headers={"X-Agent-Token": TOKEN}).status_code == 415
    big = json.dumps({"messages": [{"role": "user", "content": "x" * (server.MAX_BODY_BYTES + 1)}]})
    r = client.post("/chat", content=big, headers=H)
    assert r.status_code == 413 and r.json()["error"]["code"] == "body_too_large"


@pytest.mark.parametrize("body", [
    "not json",
    json.dumps([]),
    json.dumps({"messages": []}),
    json.dumps({"messages": Q, "extra": 1}),
    json.dumps({"messages": [{"role": "assistant", "content": "hi"}]}),
    json.dumps({"messages": [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}]}),
    json.dumps({"messages": [{"role": "user", "content": "a"}, {"role": "user", "content": "b"}]}),
    json.dumps({"messages": [{"role": "user", "content": "  "}]}),
    json.dumps({"messages": [{"role": "user", "content": 5}]}),
    json.dumps({"messages": [{"role": "user", "content": "a", "name": "x"}]}),
    json.dumps({"messages": [{"role": "user", "content": "x" * 2001}]}),
    json.dumps({"messages": [{"role": "system", "content": "a"}]}),
])
def test_bad_bodies(body):
    claude = StreamClaude([])
    client, _ = make(claude)
    r = client.post("/chat", content=body, headers=H)
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_body"
    assert claude.requests == []


def test_too_many_user_messages():
    msgs = []
    for i in range(21):
        msgs.append({"role": "user", "content": f"q{i}"})
        msgs.append({"role": "assistant", "content": f"a{i}"})
    client, _ = make(StreamClaude([]))
    r = chat(client, msgs[:-1])
    assert r.status_code == 400 and "20" in r.json()["error"]["message"]


def test_stream_tool_then_answer():
    claude = StreamClaude([
        resp([tool_use("t1", "get_data_status", {})], "tool_use"),
        resp([text("Wise is best.")], "end_turn", u=usage(i=1000, o=200)),
    ])
    client, api = make(claude)
    r = chat(client, Q, {**H, "X-Request-ID": "req-abc_1"})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/event-stream")
    assert r.headers["x-request-id"] == "req-abc_1"
    ev = events(r.text)
    kinds = [k for k, _ in ev]
    assert kinds == ["tool", "tool", "text", "done"]
    assert ev[0][1] == {"name": "get_data_status", "status": "start"}
    assert ev[1][1] == {"name": "get_data_status", "status": "done"}
    assert "".join(d["text"] for k, d in ev if k == "text") == "Wise is best."
    done = ev[-1][1]
    assert done["text"] == "Wise is best." and done["stop_reason"] == "end_turn"
    assert done["passes"] == 2 and done["tools"] == ["get_data_status"]
    assert done["request_id"] == "req-abc_1" and done["cost_usd"] > 0
    # The token goes to the Go API on each tool call.
    assert api.requests and all(q.headers["X-Agent-Token"] == TOKEN for q in api.requests)


def test_history_is_sent_as_text():
    claude = StreamClaude([resp([text("Cash pickup: ...")], "end_turn")])
    client, _ = make(claude)
    msgs = Q + [{"role": "assistant", "content": "Wise is best."},
                {"role": "user", "content": "And for cash pickup?"}]
    chat(client, msgs)
    sent = claude.requests[0]["messages"]
    assert [m["role"] for m in sent] == ["user", "assistant", "user"]
    assert sent[1]["content"] == [{"type": "text", "text": "Wise is best."}]
    assert sent[2]["content"] == [{"type": "text", "text": "And for cash pickup?"}]


def test_bad_request_id_is_replaced():
    client, _ = make(StreamClaude([resp([text("ok")], "end_turn")]))
    r = chat(client, Q, {**H, "X-Request-ID": "bad id!"})
    assert len(r.headers["x-request-id"]) == 32


def test_budget_blocks_and_counts():
    budget = DailyBudget(0.0)
    claude = StreamClaude([])
    client, _ = make(claude, budget)
    ev = events(chat(client, Q).text)
    assert ev == [("error", {"code": "budget_exhausted", "message": ev[0][1]["message"],
                             "request_id": ev[0][1]["request_id"]})]
    assert claude.requests == []

    budget = DailyBudget(0.000001)
    claude = StreamClaude([resp([text("one")], "end_turn", u=usage(i=1000, o=1000))])
    client, _ = make(claude, budget)
    assert events(chat(client, Q).text)[-1][0] == "done"
    assert budget.spent > 0.000001
    assert events(chat(client, Q).text)[0][1]["code"] == "budget_exhausted"


def test_budget_resets_next_utc_day():
    day = [date(2026, 12, 17)]
    b = DailyBudget(1.0, today=lambda: day[0])
    b.add(2.0)
    assert not b.allowed()
    day[0] = date(2026, 12, 18)
    assert b.allowed() and b.spent == 0.0


def test_claude_down_gives_fallback_with_earlier_corridor():
    err = anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.test"))
    client, _ = make(StreamClaude([err]))
    msgs = Q + [{"role": "assistant", "content": "Wise is best."}, {"role": "user", "content": "Why?"}]
    ev = events(chat(client, msgs).text)
    assert [k for k, _ in ev] == ["fallback"]
    assert ev[0][1]["reason"] == "the Claude API is not reachable"
    assert "US-MX" in ev[0][1]["text"] and "no AI text" in ev[0][1]["text"]


def test_bad_request_gives_error_not_fallback():
    req = httpx.Request("POST", "https://api.anthropic.test")
    err = anthropic.BadRequestError("bad", response=httpx.Response(400, request=req), body=None)
    client, _ = make(StreamClaude([err]))
    ev = events(chat(client, Q).text)
    assert [k for k, _ in ev] == ["error"] and ev[0][1]["code"] == "model_request_error"


def test_busy(monkeypatch):
    monkeypatch.setattr(server, "MAX_CONCURRENT", 0)
    claude = StreamClaude([])
    client, _ = make(claude)
    ev = events(chat(client, Q).text)
    assert ev[0][1]["code"] == "busy" and claude.requests == []


def test_log_has_no_question_or_answer_text(caplog):
    caplog.set_level(logging.INFO, logger="reminx_agent")
    client, _ = make(StreamClaude([resp([text("SECRET-ANSWER")], "end_turn")]))
    chat(client, [{"role": "user", "content": "SECRET-QUESTION $100 Mexico"}])
    lines = [r.getMessage() for r in caplog.records]
    assert any('"outcome":"answer"' in ln for ln in lines)
    joined = "\n".join(lines)
    assert "SECRET" not in joined and TOKEN not in joined


def test_create_app_needs_token():
    with pytest.raises(ValueError):
        create_app(token="", model="claude-haiku-5-5", budget=DailyBudget(1), claude=None, reminx=None)


def test_ping_while_the_model_is_slow(monkeypatch):
    """The event loop is not blocked while a model pass waits: pings go out."""
    import time as _time

    monkeypatch.setattr(server, "PING_SECONDS", 0.05)

    class SlowStream(_Stream):
        @property
        def text_stream(self):
            _time.sleep(0.4)
            yield from super().text_stream

    claude = StreamClaude([])
    claude._stream = lambda **kw: SlowStream(resp([text("late answer")], "end_turn"))
    claude.messages = NS(stream=claude._stream)
    client, _ = make(claude)
    r = chat(client, Q)
    assert r.text.count(": ping") >= 2
    assert events(r.text)[-1][1]["text"] == "late answer"


def test_stream_hard_stop(monkeypatch):
    import time as _time

    monkeypatch.setattr(server, "PING_SECONDS", 0.05)
    monkeypatch.setattr(server, "STREAM_MAX_SECONDS", 0.2)

    class StuckStream(_Stream):
        @property
        def text_stream(self):
            _time.sleep(0.6)
            yield "x"

    claude = StreamClaude([])
    claude.messages = NS(stream=lambda **kw: StuckStream(resp([text("x")], "end_turn")))
    client, _ = make(claude)
    ev = events(chat(client, Q).text)
    assert ev[-1][0] == "error" and ev[-1][1]["code"] == "timeout"


def test_stream_read_gap_timeout():
    claude = StreamClaude([resp([text("ok")], "end_turn")])
    client, _ = make(claude)
    chat(client, Q)
    t = claude.requests[0]["timeout"]
    assert t.read == 20 and t.connect > 20


def test_listen_socket_dual_stack():
    import socket as so

    sock = server.listen_socket("::", 0)
    try:
        port = sock.getsockname()[1]
        assert sock.getsockopt(so.IPPROTO_IPV6, so.IPV6_V6ONLY) == 0
        for host, fam in (("::1", so.AF_INET6), ("127.0.0.1", so.AF_INET)):
            c = so.socket(fam, so.SOCK_STREAM)
            c.settimeout(2)
            c.connect((host, port))  # the listen backlog accepts it
            c.close()
    finally:
        sock.close()


@pytest.mark.parametrize("filtered", [False, True])
def test_chat_comparison_uses_tool_snapshot(filtered):
    args = {"corridor": "US-MX", "amount": "100"}
    if filtered:
        args["pay_out"] = ["bank_deposit"]
    client, _ = make(StreamClaude([
        resp([tool_use("t1", "compare_routes", args)], "tool_use"),
        resp([text("Here are the routes.")], "end_turn"),
    ]))
    comparison = events(chat(client, Q).text)[-1][1]["comparison"]
    assert comparison["currency"] == "MXN"
    rows = comparison["rows"]
    assert any("provider_name" in row for row in rows)
    assert any("asset" in row for row in rows) is not filtered
    assert any("bank_id" in row for row in rows) is not filtered
    rates = [float(row["effective_rate"]) for row in rows]
    assert rates == sorted(rates, reverse=True)


@pytest.mark.parametrize("tag,expected", [
    ("flow:USDC:ach", "flow"), ("fees:USDC", "fees"), ("recipient:USDC", "recipient"),
    ("time:USDC", "time"), ("time:USDC:card", None), ("text", None), ("fees:Unknown", None),
])
def test_focus_uses_only_matching_tool_rows_and_hides_tags(tag, expected):
    client, _ = make(StreamClaude([
        resp([tool_use("t1", "compare_routes", {"corridor":"US-MX", "amount":"100"})], "tool_use"),
        resp([text(f"[{tag}]\nShort answer.")], "end_turn"),
    ]))
    output = events(chat(client, Q).text)
    assert [d["text"] for k, d in output if k in ("text", "done")] == ["Short answer."] * 2
    data = output[-1][1]["comparison"]
    if expected is None:
        assert data is None
    else:
        assert data["view"] == expected and len(data["rows"]) == 1
        assert data["rows"][0]["asset"] == "USDC"


def test_history_view_uses_observed_values():
    from .fakes import quote
    api = FakeAPI(lambda req: json_response({"data": [quote(1, observed_at=req.url.params["to"])], "next_cursor": None}))
    client, _ = make(StreamClaude([
        resp([tool_use("t1", "get_quote_history", {"corridor": "US-MX", "amount": "100"})], "tool_use"),
        resp([text("[history]\nOne observation.")], "end_turn"),
    ]), api=api)
    result = events(chat(client, Q).text)[-1][1]
    assert result["comparison"] is None
    assert result["history"]["series"][0]["last"]["recipient_amount"] == quote(1)["recipient_amount"]


@pytest.mark.parametrize("question,tag,expected", [
    ("How does the money move with USDC via ACH for 500.00 USD to India?", "[text]", "flow"),
    ("show me step by step how my $500 moves through USDC until it becomes rupees in India", "", "flow"),
    ("How long does it take with USDC via ACH for 500.00 USD to India?", "[compare]", "time"),
    ("What fees apply to USDC via ACH for 500.00 USD to India?", "[fees:USDC via ACH]", "fees"),
    ("What does the recipient need for USDC via ACH for 500.00 USD to India?", "", "recipient"),
])
def test_visual_for_filtered_ach_followup(question, tag, expected):
    raw = compare_response()
    raw.update(corridor="US-IN", amount="500", results=[])
    for route in raw["routes"]["results"]:
        route["legs"][-1]["out_currency"] = "INR"
    api = FakeAPI(lambda req: json_response(raw))
    client, _ = make(StreamClaude([
        resp([tool_use("t1", "compare_routes", {"corridor":"US-IN", "amount":"500",
                                               "pay_in":["bank_account"]})], "tool_use"),
        resp([text(tag + "USDC via ACH.")], "end_turn"),
    ]), api=api)
    result = events(chat(client, [{"role":"user", "content":question}]).text)[-1][1]
    assert result["comparison"]["view"] == expected
    assert result["comparison"]["currency"] == "INR"
    assert len(result["comparison"]["rows"]) == 1
    assert result["comparison"]["rows"][0]["funding_method"] == "ach"


def test_missing_comparison_fetches_only_explicit_question():
    client, api = make(StreamClaude([resp([text("[text]USDC via ACH.")], "end_turn")]))
    question = "How does the money move with USDC via ACH for 100.00 USD to Mexico?"
    result = events(chat(client, [{"role":"user", "content":question}]).text)[-1][1]
    assert result["comparison"]["view"] == "flow"
    assert len(api.requests) == 1 and json.loads(api.requests[0].content)["corridor"] == "US-MX"


def test_focus_recovers_when_model_excludes_requested_stablecoin():
    client, api = make(StreamClaude([
        resp([tool_use("t1", "compare_routes", {"corridor":"US-MX", "amount":"100",
                                               "include_routes":False})], "tool_use"),
        resp([text("[flow:USDC:ach]USDC via ACH.")], "end_turn"),
    ]))
    result = events(chat(client, [{"role":"user","content":"How does USDC via ACH work?"}]).text)[-1][1]
    assert result["comparison"]["view"] == "flow"
    assert len(api.requests) == 2 and json.loads(api.requests[-1].content)["include_routes"]


def test_history_chart_separates_methods_and_keeps_samples_out_of_prompt():
    from .fakes import quote

    def handler(req):
        end = req.url.params["to"]
        if req.url.path == "/v1/routes/history":
            return json_response({"currency": "MXN", "data": [
                {"route_id": "ach:usdc:base:bitso", "as_of": end, "recipient_amount": "2000", "sender_total": "100"}]})
        return json_response({"data": [
            quote(1, observed_at=end), quote(2, variant="alt", observed_at=end),
            quote(3, provider="western_union", observed_at=end)], "next_cursor": None})

    claude = StreamClaude([
        resp([tool_use("t1", "get_quote_history", {"corridor":"US-MX","amount":"100","hours":168})], "tool_use"),
        resp([text("[history]Historical payouts.")], "end_turn"),
    ])
    client, _ = make(claude, api=FakeAPI(handler))
    history = events(chat(client, Q).text)[-1][1]["history"]
    assert len(history["lines"]) == 3
    assert history["hours"] == 168
    assert history["lines"][-1]["samples"][0][1] == "2000"
    prompt = str(claude.requests[-1]["messages"])
    assert "stablecoin_estimates" in prompt and "samples" not in prompt


def _same_spend_api() -> FakeAPI:
    # Real bank rows use the requested amount as sender_total, like the quotes.
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/v1/compare":
            raw = compare_response()
            for b in raw["banks"]["results"]:
                b["sender_total"] = "100.00000000"
            return json_response(raw)
        return json_response(STATUS)
    return FakeAPI(handler)


def _compare_rows(question: str) -> list[dict[str, Any]]:
    client, _ = make(StreamClaude([
        resp([tool_use("t1", "compare_routes", {"corridor":"US-MX","amount":"100"})], "tool_use"),
        resp([text("[compare]Options.")], "end_turn"),
    ]), api=_same_spend_api())
    return events(chat(client, [{"role":"user","content":question}]).text)[-1][1]["comparison"]["rows"]


def test_comparison_differences_for_same_spend_only():
    rows = _compare_rows("I use Wise. Anything cheaper?")
    assert any(row.get("difference", {}).get("provider") == "Wise" for row in rows)
    banks = [r for r in rows if "bank_id" in r]
    assert banks and all("difference" not in r for r in banks)
    wise = [r for r in rows if r.get("provider_name") == "Wise"]
    assert len(wise) > 1 and all("difference" not in r for r in wise)


def test_comparison_difference_needs_whole_provider_name():
    rows = _compare_rows("Otherwise, is anything cheaper?")
    assert all("difference" not in r for r in rows)


def test_web_history_tool_describes_selected_methods():
    claude = StreamClaude([resp([text("[text]Hi.")], "end_turn")])
    client, _ = make(claude)
    chat(client, Q)
    tool = next(t for t in claude.requests[-1]["tools"] if t["name"] == "get_quote_history")
    assert "one selected method" in tool["description"] and "stablecoin_estimates" in tool["description"]
