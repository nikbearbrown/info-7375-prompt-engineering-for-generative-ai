"""The loop in JS4 memory mode (PLAN.md section 0, review C3; section 8, decision 55). SEEDED.
Written by Claude Code (claude-opus-5-5), 2026-12-06."""
import json
import os

import js4kit
from js2kit import SeededTransport


def _loop(day=1, now=js4kit.DAY1):
    return js4kit.cli(["loop", "--config", "config/boards.json"], opener=SeededTransport(js4kit.day_routes(day)), now=now)


def test_js4_mode_refuses_absent_state_before_any_request_and_still_writes_summary(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    js4kit.setup(tmp_path)
    js4kit.add_js4_marker(tmp_path)
    t = SeededTransport(js4kit.day_routes(1))
    code = js4kit.cli(["loop", "--config", "config/boards.json"], opener=t, now=js4kit.DAY1)
    assert code == 1 and t.requests == []
    s = json.loads((tmp_path / "runs" / js4kit.R1 / "summary.json").read_text())
    assert s["exit"] == "ERROR" and "no integer version" in s["cause"]
    assert not (tmp_path / "state" / "seen.json").exists()


def test_js4_mode_refuses_versionless_state(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    js4kit.setup(tmp_path)
    assert _loop() == 0  # JS2 mode writes legacy state (no version)
    js4kit.add_js4_marker(tmp_path)
    assert _loop(2, js4kit.DAY2) == 1


def test_js4_mode_never_replaces_state_and_records_the_version_read(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    js4kit.setup(tmp_path)
    js4kit.day1(tmp_path)
    before = (tmp_path / "state" / "seen.json").read_bytes()
    assert _loop(2, js4kit.DAY2) == 0
    assert (tmp_path / "state" / "seen.json").read_bytes() == before
    s = json.loads((tmp_path / "runs" / js4kit.R2 / "summary.json").read_text())
    assert s["state_updated"] is False and s["state_version_read"] == 1 and "deferred to S8" in s["state_write"]
    assert (tmp_path / "runs" / js4kit.R2 / "state_before.json").read_bytes() == before


def test_without_the_marker_the_loop_refuses_js4_memory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    js4kit.setup(tmp_path)
    js4kit.day1(tmp_path)
    os.remove(tmp_path / "config" / "js4_budgets.json")
    before = (tmp_path / "state" / "seen.json").read_bytes()
    assert _loop(2, js4kit.DAY2) == 1
    assert (tmp_path / "state" / "seen.json").read_bytes() == before
