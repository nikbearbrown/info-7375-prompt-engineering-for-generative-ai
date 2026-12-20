"""Seeded demo tests. Added AFTER the demo code (2026-12-19). Offline: fixture prices, fake sender."""

from __future__ import annotations

from reminx_agent.alerts import AlertStore
from reminx_agent.demo import LABEL, run_demo

from .test_alerts import NOW, FakeSender
from .test_cli_gate import answers


def test_approve_sends_one_labeled_message(tmp_path):
    store, sender = AlertStore(tmp_path), FakeSender()
    out = run_demo(store, sender, "chat-1", read=answers("approve"), now=lambda: NOW)
    assert [e["outcome"] for e in out["checks"][0]] == ["sent"]
    assert out["checks"][1] == []  # the alert is closed after one send
    [(chat, msg)] = sender.sent
    assert chat == "chat-1"
    assert msg.startswith(f"[{LABEL}] ") and "1995.50000000" in msg
    [alert] = store.alerts()
    assert alert["data"]["label"] == LABEL and alert["status"] == "sent"


def test_refuse_sends_nothing(tmp_path):
    store, sender = AlertStore(tmp_path), FakeSender()
    out = run_demo(store, sender, "chat-1", read=answers("refuse"), now=lambda: NOW)
    assert out == {"decision": "refuse", "checks": []}
    assert sender.sent == [] and store.alerts() == []


def test_label_is_inside_the_hash(tmp_path, capsys):
    store = AlertStore(tmp_path)
    run_demo(store, FakeSender(), "chat-1", read=answers("defer"), now=lambda: NOW)
    out = capsys.readouterr().out
    assert f"***** {LABEL} *****" in out and f'"label": "{LABEL}"' in out
