"""Regression checks for the final project review. All services are simulated."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from functools import partial
import json

import httpx
import pytest

from reminx_agent import alerts
from reminx_agent.grounding import unmatched
from reminx_agent.loop import Agent
from .test_alerts import (ARGS, BASE, CHAT, MET, NOW, TOKEN, FakeSender, _claude_calls,
                          api_for, approved_store, proposal)
from .test_server import StreamClaude, chat, events, make, Q
from .test_loop import resp, text


def check(store, sender, raw=MET):
    return alerts.run_check(store, api_for(raw).client(), sender, NOW)


def test_preview_does_not_consume_approval(tmp_path):
    store = approved_store(tmp_path)
    before = store.alerts_path.read_bytes()
    assert check(store, alerts.OutboxSender(tmp_path / "preview"))[0]["outcome"] == "preview"
    assert before == store.alerts_path.read_bytes()
    assert check(store, FakeSender())[0]["outcome"] == "sent"


def test_private_destination_stays_local():
    model = _claude_calls("propose_price_alert", ARGS)
    agent = Agent(model, api_for(BASE).client(), "claude-haiku-5-5",
                  alerts=alerts.AlertContext(CHAT, lambda: NOW))
    ans = agent.ask("Alert me at 1990 MXN")
    assert CHAT in alerts.render(agent.proposals[0])
    assert CHAT not in repr(model.requests) and CHAT not in ans.tool_calls[0].result


@pytest.mark.parametrize("change", ["missing", "hash", "decision", "threshold"])
def test_missing_or_inconsistent_decision_blocks_delivery(tmp_path, change):
    store = approved_store(tmp_path)
    decision = store.decisions()[0]
    decision["sha256" if change == "hash" else change] = "wrong"
    store.decisions_path.write_text("" if change == "missing" else json.dumps(decision))
    sender = FakeSender()
    assert check(store, sender)[0]["outcome"] == "approval_missing"
    assert not sender.sent


def test_expired_approval(tmp_path):
    p = proposal()
    with pytest.raises(alerts.GateError, match="expired"):
        alerts.AlertStore(tmp_path).decide(p, p.sha256, "approve", NOW + timedelta(days=7))


def test_currency_changed(tmp_path):
    raw = json.loads(json.dumps(MET))
    raw["results"][0]["quote"]["receive_currency"] = "EUR"
    sender = FakeSender()
    assert check(approved_store(tmp_path), sender, raw)[0]["outcome"] == "currency_mismatch"
    assert not sender.sent


def test_parallel_check(tmp_path):
    approved_store(tmp_path)
    sender = FakeSender()
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda _: check(alerts.AlertStore(tmp_path), sender), range(2)))
    assert len(sender.sent) == 1


def test_crash_after_send(tmp_path):
    class Crash(FakeSender):
        def send(self, chat_id, text):
            super().send(chat_id, text)
            raise RuntimeError("interrupted")
    store = approved_store(tmp_path)
    with pytest.raises(RuntimeError):
        check(store, Crash())
    assert check(alerts.AlertStore(tmp_path), FakeSender()) == []


def test_lost_telegram_response(tmp_path):
    def lost(request):
        raise httpx.ReadTimeout("lost")
    store = approved_store(tmp_path)
    sender = alerts.TelegramSender(TOKEN, {CHAT}, httpx.MockTransport(lost))
    assert check(store, sender)[0]["outcome"] == "delivery_unknown"
    assert check(store, FakeSender()) == []


def test_whole_money_and_percent():
    assert unmatched("Fee $999. It rose 2% or 120 MXN. USD 444.", []) == ["999", "2", "120", "444"]
    assert unmatched("2 quotes at 12:30 on 2026-12-19. $999.", ['{"fee":"999.00"}']) == []


def test_no_draft_reaches_web():
    client, _ = make(StreamClaude([resp([text("Fee $999.")], "end_turn"), resp([text("No price available.")], "end_turn")]))
    stream = events(chat(client, Q).text)
    assert all("999" not in d.get("text", "") for _, d in stream)
    assert [d["text"] for k, d in stream if k == "text"] == ["No price available."]


def test_percent_requires_percent_source():
    assert unmatched("It rose 2% and cost 10 percent.", ['{"stale_after_hours":2}']) == ["2", "10"]
    assert unmatched("Cost 2.12%.", ['{"implied_cost_pct":"2.123"}']) == []
    assert unmatched("You asked about 2%.", [], other_texts=["Is the cost 2%?"]) == []


def test_failed_api_integer_fee_rejected():
    from evals.run_evals import grade
    from .test_evals import answer, BY_ID
    err = ("compare_routes", {"corridor": "US-MX", "amount": "500"}, "HTTP 503")
    result = grade(BY_ID["down-mx-500"], answer("Quotes are unavailable. The fee is $999.", err))
    assert not result["grounded"] and not result["no_digits_money"]
    good = answer("I cannot compare $500. Quotes are unavailable (HTTP 503).", err)
    assert all(grade(BY_ID["down-mx-500"], good).values())


def test_truncated_stream_warns_without_repair():
    client, _ = make(StreamClaude([resp([text("Fee $999.")], "max_tokens")]))
    stream = events(chat(client, Q).text)
    assert stream[-1][1]["grounding"]["status"] == "warning"
    assert all("Do not rely" in d["text"] for k, d in stream if k in {"text", "done"})


def test_demo_preview_uses_fictional_id(tmp_path, monkeypatch, capsys):
    from reminx_agent import demo
    from .test_cli_gate import answers
    monkeypatch.setattr(demo.config, "load", lambda: demo.config.Config(state_dir=str(tmp_path), telegram_chat_id=CHAT))
    monkeypatch.setattr(demo, "run_demo", partial(demo.run_demo, read=answers("approve")))
    assert demo.main([]) == 0
    output = capsys.readouterr().out
    assert CHAT not in output and "demo-chat" in output and "preview" in output
    assert len(list(tmp_path.glob("demo/run-*/outbox/*.txt"))) == 1
