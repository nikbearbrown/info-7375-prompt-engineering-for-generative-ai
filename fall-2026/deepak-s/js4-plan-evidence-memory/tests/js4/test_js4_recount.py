"""The trace recount catches a planted error: the trace says N, a SEEDED summary claims another
number (the brief's "42 in the trace, 99 in the claim"). Written by Claude Code (claude-opus-5-5),
2026-12-06."""
import json
import os

import pytest

import js4kit
from js4kit import R2, load

RUN = f"runs/{R2}"


@pytest.fixture(scope="module")
def td(tmp_path_factory):
    path = tmp_path_factory.mktemp("recount")
    js4kit.two_day(path)
    return path


def _plant(path, change):
    s = load(path, f"{RUN}/summary.json")
    change(s)
    out = path / "fixtures" / "seeded" / "SEEDED_summary_planted_wrong.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(s, indent=2))
    return "fixtures/seeded/SEEDED_summary_planted_wrong.json"


def _check(path, summary):
    cwd = os.getcwd()
    os.chdir(path)
    try:
        return js4kit.cli(["check", "--run", RUN, "--summary", summary])
    finally:
        os.chdir(cwd)


def test_planted_requests_used_is_caught(td, capsys):
    rel = _plant(td, lambda s: s.update(requests_used=99))
    assert _check(td, rel) == 7
    out = capsys.readouterr().out
    assert "the trace says 3, the summary says 99" in out
    rc = load(td, f"{RUN}/js4/recount_SEEDED_summary_planted_wrong.json")["recount"]
    assert rc["ok"] is False
    bad = [i for i in rc["items"] if not i["ok"]]
    assert [(i["trace_says"], i["summary_says"]) for i in bad] == [(3, 99)]


def test_planted_board_count_is_caught(td, capsys):
    def change(s):
        s["boards"][0]["count"] = 42
    rel = _plant(td, change)
    assert _check(td, rel) == 7
    assert "the summary says 42" in capsys.readouterr().out


def test_the_real_summary_recounts_clean(td):
    assert load(td, f"{RUN}/js4/checks.json")["recount"]["ok"] is True
