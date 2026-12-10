"""Premortem P2: a guard that never fires is not evidence."""

from __future__ import annotations

import socket

import pytest

from plan import netguard


def test_the_guard_refuses_an_inet_connection():
    netguard.install()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    with pytest.raises(netguard.NetworkAttempt) as exc:
        s.connect(("127.0.0.1", 9))
    assert "R-NET" in str(exc.value)
    s.close()


def test_the_guard_refuses_create_connection():
    netguard.install()
    with pytest.raises(netguard.NetworkAttempt):
        socket.create_connection(("127.0.0.1", 9), timeout=0.1)


def test_the_guard_refuses_connect_ex_too():
    netguard.install()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    with pytest.raises(netguard.NetworkAttempt):
        s.connect_ex(("127.0.0.1", 9))
    s.close()


def test_installing_twice_is_harmless():
    netguard.install()
    netguard.install()
    assert netguard.is_installed()


def test_the_attempt_is_recorded_not_only_raised():
    netguard.install()
    before = len(netguard.attempts())
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    with pytest.raises(netguard.NetworkAttempt):
        s.connect(("127.0.0.1", 9))
    s.close()
    assert len(netguard.attempts()) == before + 1


def test_the_run_reports_zero_and_the_guard_was_installed(run_log):
    assert run_log["netguard_installed"] is True
    assert run_log["network_attempts"] == []
    net = next(b for b in run_log["budgets"]
               if b["budget"] == "network_connections")
    assert net["observed"] == 0 and net["limit"] == 0


def test_no_step_declares_net(plan):
    for s in plan["steps"]:
        assert "net" not in s["permissions"]
        for verb in s["permissions"].values():
            assert not any(str(v).startswith("net:") for v in verb)
