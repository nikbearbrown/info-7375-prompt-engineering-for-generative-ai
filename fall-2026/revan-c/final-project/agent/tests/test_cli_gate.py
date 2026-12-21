"""CLI gate prompt tests. Added AFTER the implementation (2026-12-19), unlike test_alerts.py."""

from __future__ import annotations

from reminx_agent.alerts import AlertStore
from reminx_agent.cli import gate

from .test_alerts import NOW, proposal


def answers(*xs: str):
    it = iter(xs)

    def read(_prompt: str) -> str:
        try:
            return next(it)
        except StopIteration:
            raise EOFError from None
    return read


def test_approve_saves_alert(tmp_path, capsys):
    p = proposal()
    store = AlertStore(tmp_path)
    assert gate([p], store, read=answers("approve"), now=lambda: NOW) == ["approve"]
    assert store.alerts()[0]["sha256"] == p.sha256
    out = capsys.readouterr().out
    assert p.sha256 in out and "nothing is saved or sent yet" in out


def test_bad_answer_asks_again_then_refuse(tmp_path):
    store = AlertStore(tmp_path)
    assert gate([proposal()], store, read=answers("yes", "ok", "REFUSE"), now=lambda: NOW) == ["refuse"]
    assert store.alerts() == []


def test_end_of_input_is_defer(tmp_path):
    store = AlertStore(tmp_path)
    assert gate([proposal()], store, read=answers(), now=lambda: NOW) == ["defer"]
    assert store.alerts() == []
    assert store.decisions()[-1]["decision"] == "defer"


def test_replay_is_reported_not_raised(tmp_path, capsys):
    p = proposal()
    store = AlertStore(tmp_path)
    gate([p], store, read=answers("approve"), now=lambda: NOW)
    assert gate([p], store, read=answers("approve"), now=lambda: NOW) == ["rejected"]
    assert len(store.alerts()) == 1
    assert "already_approved" in capsys.readouterr().out
