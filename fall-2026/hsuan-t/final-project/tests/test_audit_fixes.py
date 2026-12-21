"""Tests for the bugs the fresh audit reviewer found (F11, audit/reviewer-raw.txt), one group per
finding id, so `pytest -k F4` runs exactly the proof for that finding.

Why a separate file: each test was written to fail on the code the reviewer read, and the failing
output was saved before the fix (evidence/audit-fix-<id>-before.txt). Keeping them together makes
that before / after pair easy to rerun. SEEDED: fake boards and a fake Claude, no network, no tokens.
"""

import json
from datetime import datetime, timedelta, timezone

import pytest

from agent.__main__ import main
from agent.budget import Limits
from agent.claude.reply import Reply
from agent.common.errors import ClaudeCallError
from agent.common.paths import Paths
from agent.common.policy import Policy, PolicyError
from agent.run import run_once

NOW = datetime(2026, 12, 20, 13, 0, tzinfo=timezone.utc)
TEXT = "<p>Build payment APIs.</p><ul><li>Experience with Python</li></ul>"
STRIPE = {"name": "stripe", "ats": "greenhouse", "slug": "stripe"}


def _body(ids):
    jobs = [{"id": i, "title": "Backend Engineer", "location": {"name": "New York, NY, United States"},
             "content": TEXT, "absolute_url": f"https://stripe.com/jobs/{i}"} for i in ids]
    return json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}).encode()


def _paths(tmp_path, boards=(STRIPE,), queue=None, waiting=None):
    (tmp_path / "data").mkdir(exist_ok=True)
    (tmp_path / "data" / "boards.json").write_text(json.dumps({"boards": list(boards)}))
    if queue is not None or waiting is not None:
        (tmp_path / "state").mkdir(exist_ok=True)
        (tmp_path / "state" / "queue.json").write_text(json.dumps(queue or []))
        (tmp_path / "state" / "waiting.json").write_text(json.dumps(waiting or []))
    return Paths(out=tmp_path, repo=tmp_path)


def _good(system, user, timeout_s=None):
    return Reply(json.dumps({
        "role_kind": {"value": "engineering", "quote": "Build payment APIs."},
        "required_skills": [{"skill": "Python", "alternatives": [], "quote": "Experience with Python"}],
        "required_concepts": [], "preferred_skills": [], "years_required": None, "years_cap": None,
        "no_sponsorship": None, "salary_max": None}), "end_turn")


def _down(system, user, timeout_s=None):
    raise ClaudeCallError("claude -p failed (error_during_execution): not logged in")


def _run(paths, ids, ask=_good, **kw):
    return run_once(paths, fetch=lambda url: _body(ids), ask=ask,
                    limits=Limits(boards=3, claude_calls=40), now=NOW, label="SEEDED", **kw)


def _card(board, pid):
    return {"board": board, "posting_id": pid, "title": "Old card", "location": "", "url": "",
            "label": "apply", "reason": "waited", "quotes": [], "text_sha256": "0" * 64}


# ---- F4: a run where Claude cannot be reached must not end `finished` ------------------------

def test_F4_every_claude_call_failing_ends_error_and_requeues_everything(tmp_path):
    r = _run(_paths(tmp_path), [1, 2, 3, 4, 5], ask=_down)
    assert r.exit == "error" and "Claude could not be reached" in r.reason
    assert r.counts["claude_calls"] == 2           # two failures in a row stop the spending
    assert r.queued == 5 and r.counts["cards_shown"] == 0
    replies = [json.loads(x) for x in (r.run_dir / "claude_replies.jsonl").read_text().splitlines()]
    assert len(replies) == 2 and all("not logged in" in x["error"] for x in replies)


def test_F4_some_calls_failing_ends_incomplete_and_the_failed_posting_is_retried(tmp_path):
    paths = _paths(tmp_path)
    answers = iter([_down, _good, _good])
    r = _run(paths, [1, 2, 3], ask=lambda s, u, timeout_s=None: next(answers)(s, u))
    assert r.exit == "incomplete" and r.queued == 1 and r.counts["claude_calls_failed"] == 1
    r2 = _run(paths, [1, 2, 3])                     # Claude is back: only the failed one is asked
    assert r2.exit == "finished" and r2.counts["claude_calls"] == 1 and r2.queued == 0


# ---- F2: a list nobody answered is not lost -----------------------------------------------------

def test_F2_a_list_nobody_answered_comes_back_on_the_next_list(tmp_path):
    paths = _paths(tmp_path)
    r1 = _run(paths, [1, 2])
    assert r1.counts["cards_shown"] == 2
    r2 = _run(paths, [1, 2])                        # nothing new; nobody opened the gate
    assert [c["posting_id"] for c in json.loads((r2.run_dir / "cards.json").read_text())] == ["1", "2"]


def test_F2_approve_or_refuse_takes_the_cards_out(tmp_path, monkeypatch):
    paths = _paths(tmp_path)
    r1 = _run(paths, [1, 2])
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    replies = iter(["", "1 2"])                      # approve none, refuse cards 1 and 2 (per card)
    monkeypatch.setattr("builtins.input", lambda q: next(replies))
    assert main(["gate", str(r1.run_dir)]) == 1
    r2 = _run(paths, [1, 2])
    assert r2.counts["cards_shown"] == 0


# ---- F6: cards that waited go first; closed ones are dropped ---------------------------------

def test_F6_a_waiting_card_goes_before_new_cards(tmp_path):
    paths = _paths(tmp_path, waiting=[_card("zeta", "9")])     # its board is not watched today
    r = _run(paths, list(range(1, 21)))                         # 20 new apply cards
    shown = json.loads((r.run_dir / "cards.json").read_text())
    assert shown[0]["board"] == "zeta" and len(shown) == 20


def test_F6_a_waiting_card_whose_posting_closed_is_dropped_and_counted(tmp_path):
    paths = _paths(tmp_path, waiting=[_card("stripe", "999")])
    r = _run(paths, [1])
    assert r.counts["waiting_dropped_closed"] == 1
    assert "999" not in [c["posting_id"] for c in json.loads((r.run_dir / "cards.json").read_text())]


def test_F6_shown_keeps_the_order_it_is_given():
    from agent.morning_list import shown
    cards = [_card("zeta", "1"), _card("alpha", "2"), _card("beta", "3")]
    assert [c["board"] for c in shown(cards, limit=2)[0]] == ["zeta", "alpha"]


# ---- F3: shared failures end `error` with a reason, not a traceback ---------------------------

def test_F3_an_unknown_board_type_ends_error(tmp_path):
    paths = _paths(tmp_path, boards=[{"name": "acme", "ats": "lever", "slug": "acme"}])
    r = _run(paths, [1])
    assert r.exit == "error" and "ats" in r.reason


def test_F3_a_malformed_queue_entry_ends_error(tmp_path):
    paths = _paths(tmp_path, queue=[["stripe"]])
    r = _run(paths, [1])
    assert r.exit == "error" and "queue.json" in r.reason


def test_F3_a_policy_refusal_mid_run_ends_error_and_keeps_the_record(tmp_path):
    paths = _paths(tmp_path)
    policy = Policy.for_run(paths, claude_via="cli")
    allowed = policy.check_action

    def refuse_claude(name):
        if name == "call_claude":
            raise PolicyError("refused: test")
        allowed(name)
    policy.check_action = refuse_claude
    r = _run(paths, [1], policy=policy)
    assert r.exit == "error" and "refused: test" in r.reason
    assert json.loads((r.run_dir / "summary.json").read_text())["exit"] == "error"


# ---- F5: one call cannot run past the Claude time that is left --------------------------------

def test_F5_each_call_gets_at_most_the_claude_time_left(tmp_path):
    seen = []

    def ask(system, user, timeout_s=None):
        seen.append(timeout_s)
        return _good(system, user)
    run_once(_paths(tmp_path), fetch=lambda url: _body([1]), ask=ask,
             limits=Limits(boards=3, claude_calls=40, claude_seconds=50.0), now=NOW)
    assert seen and seen[0] is not None and 0 < seen[0] <= 50.0


def test_F5_the_cli_uses_the_lower_of_its_cap_and_the_limit_given(monkeypatch):
    from agent.claude import cli
    got = {}

    class Done:
        returncode, stderr = 0, ""
        stdout = json.dumps({"result": "{}", "stop_reason": "end_turn", "modelUsage": {}, "usage": {}})

    def fake_run(cmd, **kw):
        got["timeout"] = kw["timeout"]
        return Done()
    monkeypatch.setattr(cli, "find_claude", lambda: "claude")
    monkeypatch.setattr(cli.subprocess, "run", fake_run)
    cli.make_ask(timeout_s=300)("system", "user", timeout_s=12.5)
    assert got["timeout"] == 12.5


# ---- F7: a text "&lt;" in real HTML is kept, not read as a tag --------------------------------

def test_F7_a_text_less_than_sign_in_real_html_survives():
    from agent.quote_check import plain_text
    t = plain_text("<li>&lt;2 years of experience</li><li>Python</li>")
    assert "<2 years of experience" in t and "Python" in t


def test_F7_greenhouse_escaped_html_reads_as_before():
    from agent.quote_check import plain_text
    assert plain_text("&lt;p&gt;Pay &amp;amp; equity&lt;/p&gt;").strip() == "Pay & equity"


# ---- F17: duplicate skills and dropped queue entries -------------------------------------------

def test_F17_a_skill_listed_twice_is_one_missing_item():
    from agent.decide import missing_required
    req = [{"skill": "Go", "alternatives": []}, {"skill": "Go", "alternatives": []}]
    assert missing_required(req, ["Python"], {}) == ("Go",)


def test_F17_a_queued_posting_that_closed_is_counted_in_the_summary(tmp_path):
    paths = _paths(tmp_path, queue=[["stripe", "999"]])
    r = _run(paths, [1])
    assert r.counts["queue_dropped_closed"] == 1


# ---- audit F12 (Isaac, 2026-12-20: "抓失敗不會重試嗎？這感覺要修"): one retry on a passing fault ----

from agent.common.errors import FetchError
import agent.run as run_mod


def _flaky(errors, ids=(1,)):
    """A board that fails with the given errors first, then answers."""
    calls = {"n": 0}

    def fetch(url):
        calls["n"] += 1
        if calls["n"] <= len(errors):
            raise errors[calls["n"] - 1]
        return _body(list(ids))
    return fetch, calls


def test_F12_a_timeout_is_retried_once_and_the_board_ends_ok(tmp_path, monkeypatch):
    monkeypatch.setattr(run_mod, "RETRY_WAIT_S", 0, raising=False)
    fetch, calls = _flaky([FetchError("timed out", "timeout")])
    r = run_once(_paths(tmp_path), fetch=fetch, ask=_good, limits=Limits(boards=3, claude_calls=40),
                 now=NOW, label="SEEDED")
    assert calls["n"] == 2 and r.exit == "finished"


def test_F12_a_503_is_retried_but_a_404_is_not(tmp_path, monkeypatch):
    (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    monkeypatch.setattr(run_mod, "RETRY_WAIT_S", 0, raising=False)
    fetch, calls = _flaky([FetchError("HTTP 503", "http", 503)])
    r = run_once(_paths(tmp_path / "a"), fetch=fetch, ask=_good, limits=Limits(boards=3, claude_calls=40),
                 now=NOW, label="SEEDED")
    assert calls["n"] == 2 and r.exit == "finished"
    fetch, calls = _flaky([FetchError("HTTP 404", "http", 404)])
    r = run_once(_paths(tmp_path / "b"), fetch=fetch, ask=_good, limits=Limits(boards=3, claude_calls=40),
                 now=NOW, label="SEEDED")
    assert calls["n"] == 1 and r.exit == "error"         # the only board failed: "no board ended ok"


def test_F12_only_one_retry_then_the_board_fails_and_the_run_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(run_mod, "RETRY_WAIT_S", 0, raising=False)
    err = FetchError("connection reset", "connection")
    fetch, calls = _flaky([err, err, err])
    r = run_once(_paths(tmp_path), fetch=fetch, ask=_good, limits=Limits(boards=3, claude_calls=40),
                 now=NOW, label="SEEDED")
    assert calls["n"] == 2 and r.exit == "error"


def test_F12_the_retry_counts_against_the_request_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(run_mod, "RETRY_WAIT_S", 0, raising=False)
    fetch, calls = _flaky([FetchError("timed out", "timeout")])
    r = run_once(_paths(tmp_path), fetch=fetch, ask=_good, limits=Limits(boards=3, claude_calls=40, requests=1),
                 now=NOW, label="SEEDED")
    assert calls["n"] == 1 and r.exit == "error"     # no request left for a retry


# ---- --persona: a real person's files from a folder outside personas/ (Isaac's trial) ----

def test_persona_folder_is_read_instead_of_aarav(tmp_path, monkeypatch):
    import shutil
    from agent.common.policy import PACKAGE
    me = tmp_path / "me"
    me.mkdir()
    shutil.copy(PACKAGE / "personas" / "aarav-patel.profile.json", me / "profile.json")
    shutil.copy(PACKAGE / "personas" / "aarav-patel.resume.json", me / "resume.json")
    prof = json.loads((me / "profile.json").read_text())
    prof["target_roles"] = ["data scientist"]          # no posting title matches: all cut at step 1
    (me / "profile.json").write_text(json.dumps(prof))
    paths = _paths(tmp_path)
    paths = Paths(out=paths.out, repo=paths.repo, persona=me)
    r = run_once(paths, fetch=lambda url: _body([1, 2]), ask=_good, limits=Limits(boards=3, claude_calls=40),
                 now=NOW, label="SEEDED")
    assert r.counts["claude_calls"] == 0           # Aarav's roles would have sent both to Claude


def test_persona_folder_is_the_only_extra_read(tmp_path):
    me = tmp_path / "me"
    me.mkdir()
    policy = Policy.for_run(Paths(out=tmp_path, repo=tmp_path, persona=me), claude_via="cli")
    policy.check_read(me / "resume.json")
    with pytest.raises(PolicyError):
        policy.check_read(tmp_path / "other" / "resume.json")
