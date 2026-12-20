"""Tests for the price-alert gate (docs/final-project/gate-contract.md).

Written BEFORE the implementation (2026-12-19). Each test names the contract rule it checks.
Free and offline: a fake Reminx API, a fake Claude client and a fake Telegram API.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS

import httpx
import pytest

from reminx_agent import alerts, policy
from reminx_agent.alerts import AlertContext, AlertStore, GateError, SendError, TelegramSender
from reminx_agent.loop import Agent
from reminx_agent.tools import TOOLS, ToolError

from .fakes import FakeAPI, compare_response, json_response, quote
from .test_loop import FakeClaude, text, tool_use, usage

NOW = datetime(2026, 12, 19, 15, 0, tzinfo=timezone.utc)
CHAT = "111222333"
TOKEN = "123456:SECRET-TOKEN-VALUE"
ARGS = {"corridor": "US-MX", "amount": "100", "provider": "wise", "threshold": "1990"}


# ---- helpers -------------------------------------------------------------------


def compare_with(*quotes: tuple[str, str, str]) -> dict:
    """A /v1/compare response whose direct results are (provider, recipient_amount, pay_out) quotes."""
    raw = compare_response(n_results=0, with_routes=False, with_banks=False)
    raw["results"] = [
        {"rank": i + 1, "quote_id": 500 + i, "effective_rate": "19.5", "benchmark_recipient": "1992.53",
         "implied_cost_pct": "1.0", "implied_cost": "1.0", "flags": [],
         "quote": quote(500 + i, provider=p, recipient=r, pay_out=po)}
        for i, (p, r, po) in enumerate(quotes)
    ]
    return raw


def api_for(raw: dict) -> FakeAPI:
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/v1/compare":
            return json_response(raw)
        return json_response({"error": {"code": "not_found", "message": "no"}}, 404)
    return FakeAPI(handler)


BASE = compare_with(("wise", "1958.37000000", "bank_deposit"), ("wise", "1960.10000000", "bank_deposit"),
                    ("western_union", "1940.00000000", "cash_pickup"))


def proposal(raw: dict = BASE, args: dict = ARGS, now: datetime = NOW):
    return alerts.build_proposal(api_for(raw).client(), dict(args), chat_id=CHAT, now=now)


class FakeSender:
    def __init__(self, fail: bool = False):
        self.sent: list[tuple[str, str]] = []
        self.fail = fail

    def send(self, chat_id: str, text: str) -> None:
        if self.fail:
            raise SendError("Telegram refused the message.")
        self.sent.append((chat_id, text))


def approved_store(tmp_path, p=None) -> AlertStore:
    p = p or proposal()
    store = AlertStore(tmp_path)
    store.decide(p, p.sha256, "approve", now=NOW)
    return store


# ---- policy (P1–P3) --------------------------------------------------------------


def test_policy_classes():  # P3
    for t in TOOLS:
        assert policy.POLICY[t["name"]] == "read"
    assert policy.POLICY["propose_price_alert"] == "propose"
    assert policy.POLICY["create_price_alert"] == "write"
    assert policy.POLICY["send_telegram"] == "send"


def test_model_tools_never_write_or_send():  # P1, P2
    read_only = policy.model_tools(alerts_enabled=False)
    with_alerts = policy.model_tools(alerts_enabled=True)
    assert "propose_price_alert" not in read_only
    assert "propose_price_alert" in with_alerts
    for name in with_alerts:
        assert policy.POLICY[name] in ("read", "propose")


def test_unknown_tool_has_no_policy_and_is_refused():  # P3
    with pytest.raises(policy.PolicyError):
        policy.check_model_call("delete_everything", alerts_enabled=True)
    with pytest.raises(policy.PolicyError):
        policy.check_model_call("create_price_alert", alerts_enabled=True)
    with pytest.raises(policy.PolicyError):
        policy.check_model_call("send_telegram", alerts_enabled=True)


def _claude_calls(name: str, args: dict) -> FakeClaude:
    return FakeClaude([
        NS(content=[tool_use("t1", name, args)], stop_reason="tool_use", usage=usage(), model="claude-haiku-5-5"),
        NS(content=[text("ok")], stop_reason="end_turn", usage=usage(), model="claude-haiku-5-5"),
    ])


def test_service_agent_cannot_propose():  # P2: the deployed service stays read-only
    api = api_for(BASE)
    claude = _claude_calls("propose_price_alert", ARGS)
    agent = Agent(claude, api.client(), "claude-haiku-5-5")
    ans = agent.ask("Alert me")
    assert ans.tool_calls[0].is_error
    assert api.requests == []
    assert "propose_price_alert" not in {t["name"] for t in claude.requests[0]["tools"]}


@pytest.mark.parametrize("name", ["create_price_alert", "send_telegram"])
def test_model_cannot_call_write_or_send(name):  # P1
    api = api_for(BASE)
    claude = _claude_calls(name, {"chat_id": CHAT, "text": "hi"})
    agent = Agent(claude, api.client(), "claude-haiku-5-5", alerts=AlertContext(chat_id=CHAT, now=lambda: NOW))
    ans = agent.ask("Do it")
    assert ans.tool_calls[0].is_error
    assert api.requests == []
    assert agent.proposals == []


def test_cli_agent_gets_proposal_and_writes_nothing():  # flow step 1
    api = api_for(BASE)
    claude = _claude_calls("propose_price_alert", ARGS)
    agent = Agent(claude, api.client(), "claude-haiku-5-5", alerts=AlertContext(chat_id=CHAT, now=lambda: NOW))
    ans = agent.ask("Tell me when Wise gives 1990 MXN for $100")
    assert not ans.tool_calls[0].is_error
    assert len(agent.proposals) == 1
    assert agent.proposals[0].sha256 not in ans.tool_calls[0].result  # local gate only


# ---- the proposal (section 3) ------------------------------------------------------


def test_proposal_values_come_from_the_api():
    p = proposal()
    d = p.data
    assert (d["corridor"], d["amount"], d["provider"]) == ("US-MX", "100", "wise")
    assert d["condition"] == {"field": "recipient_amount", "op": ">=", "threshold": "1990", "currency": "MXN"}
    # The best current Wise quote, exactly as the API sent it.
    assert d["current"] == {"recipient_amount": "1960.10000000", "quote_id": 501,
                            "observed_at": "2026-12-17T19:00:52.32Z"}
    assert d["channel"] == "telegram" and d["chat_id"] == CHAT
    assert d["max_sends"] == 1
    assert d["created_at"] == NOW.isoformat()
    assert d["expires_at"] == (NOW + timedelta(days=7)).isoformat()


def test_proposal_hash_is_canonical_sha256():
    p = proposal()
    canon = json.dumps(p.data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    assert p.sha256 == hashlib.sha256(canon).hexdigest()


def test_render_shows_everything_the_hash_covers():
    p = proposal()
    shown = alerts.render(p)
    for v in ("US-MX", "wise", "1990", "MXN", "1960.10000000", CHAT, p.sha256, p.data["message"],
              p.data["expires_at"]):
        assert v in shown


def test_pay_out_filter():
    p = proposal(args={**ARGS, "provider": "western_union", "pay_out": "cash_pickup", "threshold": "1950"})
    assert p.data["pay_out"] == "cash_pickup"
    assert p.data["current"]["recipient_amount"] == "1940.00000000"


# ---- proposal refusals (R1–R6) -------------------------------------------------------


@pytest.mark.parametrize("bad", [
    {**ARGS, "corridor": "Mexico"},
    {**ARGS, "provider": "Wise Inc!"},
    {**ARGS, "threshold": "lots"},
    {**ARGS, "threshold": "-5"},
    {k: v for k, v in ARGS.items() if k != "threshold"},
    {**ARGS, "chat_id": "999"},  # the model may not choose the recipient
])
def test_r1_bad_input_refused_before_http(bad):
    api = api_for(BASE)
    with pytest.raises(ToolError):
        alerts.build_proposal(api.client(), bad, chat_id=CHAT, now=NOW)
    assert api.requests == []


def test_r2_amount_without_direct_quotes():
    api = api_for(BASE)
    with pytest.raises(ToolError, match="direct quotes"):
        alerts.build_proposal(api.client(), {**ARGS, "amount": "300"}, chat_id=CHAT, now=NOW)
    assert api.requests == []


def test_r3_no_current_quote_for_provider():
    with pytest.raises(ToolError, match="no current"):
        proposal(raw=compare_with(("western_union", "1940.00000000", "cash_pickup")))


def test_r4_condition_already_true():
    with pytest.raises(ToolError, match="already"):
        proposal(args={**ARGS, "threshold": "1900"})


def test_r5_api_down():
    api = FakeAPI(lambda req: json_response({"error": {"code": "x", "message": "down"}}, 503))
    with pytest.raises(ToolError):
        alerts.build_proposal(api.client(), dict(ARGS), chat_id=CHAT, now=NOW)


def test_r6_alerts_not_set_up():
    api = api_for(BASE)
    with pytest.raises(ToolError, match="not set up"):
        alerts.build_proposal(api.client(), dict(ARGS), chat_id="", now=NOW)
    assert api.requests == []


# ---- gate rules (G1–G6) -----------------------------------------------------------


def test_g1_approve_with_shown_hash_makes_one_alert(tmp_path):
    p = proposal()
    store = approved_store(tmp_path, p)
    [a] = store.alerts()
    assert a["sha256"] == p.sha256 and a["data"] == p.data and a["status"] == "active"
    [d] = store.decisions()
    assert d["decision"] == "approve" and d["sha256"] == p.sha256


def test_g1_wrong_hash_is_rejected(tmp_path):
    p = proposal()
    store = AlertStore(tmp_path)
    with pytest.raises(GateError):
        store.decide(p, "0" * 64, "approve", now=NOW)
    assert store.alerts() == []
    assert store.decisions()[-1]["decision"] == "rejected"


def test_g1_proposal_changed_after_it_was_shown(tmp_path):
    p = proposal()
    shown = p.sha256
    p.data["condition"]["threshold"] = "1"  # changed after the person saw it
    store = AlertStore(tmp_path)
    with pytest.raises(GateError):
        store.decide(p, shown, "approve", now=NOW)
    assert store.alerts() == []


def test_g2_refuse(tmp_path):
    p = proposal()
    store = AlertStore(tmp_path)
    store.decide(p, p.sha256, "refuse", now=NOW)
    assert store.alerts() == []
    assert store.decisions()[-1]["decision"] == "refuse"


def test_g3_defer_then_fresh_data_needs_new_approval(tmp_path):
    first = proposal()
    store = AlertStore(tmp_path)
    store.decide(first, first.sha256, "defer", now=NOW)
    assert store.alerts() == []
    later = proposal(raw=compare_with(("wise", "1961.00000000", "bank_deposit")), now=NOW + timedelta(hours=1))
    assert later.sha256 != first.sha256
    with pytest.raises(GateError):
        store.decide(later, first.sha256, "approve", now=NOW + timedelta(hours=1))
    assert store.alerts() == []


def test_g4_no_replay(tmp_path):
    p = proposal()
    store = approved_store(tmp_path, p)
    with pytest.raises(GateError):
        store.decide(p, p.sha256, "approve", now=NOW)
    assert len(store.alerts()) == 1


def test_g4_unknown_decision(tmp_path):
    p = proposal()
    with pytest.raises(GateError):
        AlertStore(tmp_path).decide(p, p.sha256, "yes please", now=NOW)


def test_g5_decision_line_fields_and_no_secrets(tmp_path):
    p = proposal()
    approved_store(tmp_path, p)
    line = (tmp_path / "decisions.jsonl").read_text().strip()
    d = json.loads(line)
    assert {"at", "decision", "sha256", "corridor", "provider", "threshold"} <= set(d)
    assert TOKEN not in line


def test_g6_files_are_append_only(tmp_path):
    p = proposal()
    store = approved_store(tmp_path, p)
    before = (tmp_path / "alerts.jsonl").read_text()
    alerts.run_check(store, api_for(compare_with(("wise", "1995.00000000", "bank_deposit"))).client(),
                     FakeSender(), now=NOW + timedelta(hours=1))
    after = (tmp_path / "alerts.jsonl").read_text()
    assert after.startswith(before) and len(after) > len(before)


# ---- check and send (C1–C7) ----------------------------------------------------------


MET = compare_with(("wise", "1995.00000000", "bank_deposit"))


def test_c1_c3_condition_met_sends_once(tmp_path):
    store = approved_store(tmp_path)
    api = api_for(MET)
    sender = FakeSender()
    events = alerts.run_check(store, api.client(), sender, now=NOW + timedelta(hours=1))
    assert [e["outcome"] for e in events] == ["sent"]
    [(chat, msg)] = sender.sent
    assert chat == CHAT
    assert "1995.00000000" in msg and "not locked" in msg
    assert {(r.method, r.url.path) for r in api.requests} == {("POST", "/v1/compare")}


def test_c3_condition_not_met(tmp_path):
    store = approved_store(tmp_path)
    sender = FakeSender()
    events = alerts.run_check(store, api_for(BASE).client(), sender, now=NOW + timedelta(hours=1))
    assert [e["outcome"] for e in events] == ["not_met"]
    assert sender.sent == []


def test_c3_no_data(tmp_path):
    store = approved_store(tmp_path)
    sender = FakeSender()
    raw = compare_with(("western_union", "2100.00000000", "cash_pickup"))
    events = alerts.run_check(store, api_for(raw).client(), sender, now=NOW + timedelta(hours=1))
    assert [e["outcome"] for e in events] == ["no_data"]
    assert sender.sent == []


def test_c2_changed_alert_file_is_not_sent(tmp_path):
    store = approved_store(tmp_path)
    path = tmp_path / "alerts.jsonl"
    rec = json.loads(path.read_text().splitlines()[0])
    rec["data"]["chat_id"] = "999999"  # someone edits the approved recipient
    path.write_text(json.dumps(rec) + "\n")
    sender = FakeSender()
    events = alerts.run_check(store, api_for(MET).client(), sender, now=NOW + timedelta(hours=1))
    assert [e["outcome"] for e in events] == ["integrity_failed"]
    assert sender.sent == []


def test_c4_second_check_sends_nothing(tmp_path):
    store = approved_store(tmp_path)
    sender = FakeSender()
    alerts.run_check(store, api_for(MET).client(), sender, now=NOW + timedelta(hours=1))
    events = alerts.run_check(store, api_for(MET).client(), sender, now=NOW + timedelta(hours=2))
    assert len(sender.sent) == 1
    assert all(e["outcome"] != "sent" for e in events)


def test_c5_expired(tmp_path):
    store = approved_store(tmp_path)
    sender = FakeSender()
    events = alerts.run_check(store, api_for(MET).client(), sender, now=NOW + timedelta(days=8))
    assert [e["outcome"] for e in events] == ["expired"]
    assert sender.sent == []


def test_send_failure_keeps_alert_active(tmp_path):
    store = approved_store(tmp_path)
    events = alerts.run_check(store, api_for(MET).client(), FakeSender(fail=True), now=NOW + timedelta(hours=1))
    assert [e["outcome"] for e in events] == ["send_failed"]
    assert store.alerts()[0]["status"] == "active"


# ---- Telegram sender (C6, C7) ------------------------------------------------------


class FakeTelegram:
    def __init__(self, status: int = 200):
        self.requests: list[httpx.Request] = []
        self.status = status

    def transport(self) -> httpx.MockTransport:
        def handle(req: httpx.Request) -> httpx.Response:
            self.requests.append(req)
            return httpx.Response(self.status, json={"ok": self.status == 200})
        return httpx.MockTransport(handle)


def test_telegram_sends_to_bot_api():
    tg = FakeTelegram()
    TelegramSender(TOKEN, allowed_chat_ids={CHAT}, transport=tg.transport()).send(CHAT, "hello")
    [req] = tg.requests
    assert req.method == "POST"
    assert req.url.host == "api.telegram.org"
    assert req.url.path == f"/bot{TOKEN}/sendMessage"
    assert json.loads(req.content) == {"chat_id": CHAT, "text": "hello"}


def test_c6_chat_not_allowed():
    tg = FakeTelegram()
    with pytest.raises(SendError):
        TelegramSender(TOKEN, allowed_chat_ids={CHAT}, transport=tg.transport()).send("999", "hello")
    assert tg.requests == []


def test_c7_token_never_in_errors_or_repr():
    tg = FakeTelegram(status=401)
    sender = TelegramSender(TOKEN, allowed_chat_ids={CHAT}, transport=tg.transport())
    assert TOKEN not in repr(sender) and "SECRET" not in repr(sender)
    with pytest.raises(SendError) as e:
        sender.send(CHAT, "hello")
    assert "SECRET" not in str(e.value)


def test_c7_network_error_text_has_no_token():
    def boom(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"cannot reach {req.url}")
    sender = TelegramSender(TOKEN, allowed_chat_ids={CHAT}, transport=httpx.MockTransport(boom))
    with pytest.raises(SendError) as e:
        sender.send(CHAT, "hello")
    assert "SECRET" not in str(e.value)
    assert e.value.__cause__ is None and e.value.__suppress_context__
