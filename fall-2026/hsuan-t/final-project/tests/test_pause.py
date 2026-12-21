"""The pause switch (docs/03-action-surface-map.md): a file state/PAUSE stops every run before it
touches anything.

Why a test: the packet tells Isaac "create state/PAUSE and the agent stops". A claim like that in a
document is only true while a test keeps it true. SEEDED: a fake board and a fake Claude that
record whether they were called.
"""

import json
from datetime import datetime, timezone

from agent.common.paths import Paths
from agent.run import run_once

NOW = datetime(2026, 12, 20, 13, 0, tzinfo=timezone.utc)


def test_pause_file_stops_the_run_before_any_fetch_or_claude_call(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "boards.json").write_text(
        json.dumps({"boards": [{"name": "stripe", "ats": "greenhouse", "slug": "stripe"}]}))
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "PAUSE").write_text("paused by Isaac\n")
    calls = []

    def fetch(url):
        calls.append(("fetch", url))
        return b"{}"

    def ask(system, user, timeout_s=None):
        calls.append(("ask", None))
        raise AssertionError("Claude must not be called while paused")

    r = run_once(Paths(out=tmp_path, repo=tmp_path), fetch=fetch, ask=ask, now=NOW)
    # D29 (ISSUES 11.1): a pause has its own exit, so it is never mistaken for an outage.
    assert r.exit == "paused" and "PAUSE exists" in r.reason
    assert calls == []
    assert not (tmp_path / "runs").exists()          # no run record is written either


def test_without_the_pause_file_the_run_goes_on(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "boards.json").write_text(
        json.dumps({"boards": [{"name": "stripe", "ats": "greenhouse", "slug": "stripe"}]}))
    body = json.dumps({"jobs": [], "meta": {"total": 0}}).encode()
    r = run_once(Paths(out=tmp_path, repo=tmp_path), fetch=lambda url: body, ask=None, now=NOW)
    assert r.exit != "paused"
