"""Contract tests for GATE §3 (loop exits, budget, stop condition) and §7 (forbidden actions).

Why: the brief asks for a loop whose exits are designed and whose stop is not "the model said it
was done", and for a permission policy in code. These tests run the loop on a fake board and a
fake Claude (SEEDED), so they need no network and no tokens. Written before agent/run.py existed
(R36); xfail until F7 made them pass (2026-12-20).
"""

import json
from datetime import datetime, timezone

import pytest

from agent.common.paths import Paths
from agent.common.policy import Policy, PolicyError


NOW = datetime(2026, 12, 20, 13, 0, tzinfo=timezone.utc)
TEXT = "<p>Build payment APIs.</p><ul><li>Experience with Python</li></ul>"


# ---- §7 actions ------------------------------------------------------------------------------

@pytest.mark.parametrize("action", ["apply", "email", "message", "login", "submit_form", "delete_board"])
def test_forbidden_or_unknown_actions_are_refused(tmp_path, action):
    p = Policy.for_run(Paths(out=tmp_path, repo=tmp_path))
    with pytest.raises(PolicyError):
        p.check_action(action)


@pytest.mark.parametrize("action", ["fetch_board", "call_claude", "write_list", "write_state", "record_gate"])
def test_the_five_allowed_actions_pass(tmp_path, action):
    Policy.for_run(Paths(out=tmp_path, repo=tmp_path)).check_action(action)


# ---- §3 loop ---------------------------------------------------------------------------------

def _board(n):
    jobs = [{"id": 100 + i, "title": "Backend Engineer", "location": {"name": "New York, NY, United States"},
             "content": TEXT, "absolute_url": f"https://stripe.com/jobs/{100 + i}"} for i in range(n)]
    return json.dumps({"jobs": jobs, "meta": {"total": n}}).encode()


def _setup(tmp_path, n):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "boards.json").write_text(json.dumps({"boards": [{"name": "stripe", "ats": "greenhouse", "slug": "stripe"}]}))
    return Paths(out=tmp_path, repo=tmp_path), (lambda url: _board(n))


def _good_ask(system, user, timeout_s=None):
    from agent.claude.reply import Reply
    return Reply(json.dumps({
        "role_kind": {"value": "engineering", "quote": "Build payment APIs."},
        "required_skills": [{"skill": "Python", "alternatives": [], "quote": "Experience with Python"}],
        "required_concepts": [], "preferred_skills": [], "years_required": None, "years_cap": None, "no_sponsorship": None, "salary_max": None}), "end_turn")


def test_final_budget_constants():
    from agent.run import LIMITS
    assert (LIMITS.boards, LIMITS.requests, LIMITS.claude_calls, LIMITS.claude_seconds) == (3, 10, 40, 600.0)


def test_running_out_of_claude_calls_ends_budget_exhausted_and_queues_the_rest(tmp_path):
    from agent.budget import Limits
    from agent.run import run_once
    paths, fetch = _setup(tmp_path, 5)
    r = run_once(paths, fetch=fetch, ask=_good_ask, limits=Limits(boards=3, claude_calls=2), now=NOW)
    assert r.exit == "budget-exhausted" and r.queued == 3


def test_the_queue_goes_first_next_run_and_then_the_run_finishes(tmp_path):
    from agent.budget import Limits
    from agent.run import run_once
    paths, fetch = _setup(tmp_path, 5)
    run_once(paths, fetch=fetch, ask=_good_ask, limits=Limits(boards=3, claude_calls=2), now=NOW)
    r = run_once(paths, fetch=fetch, ask=_good_ask, limits=Limits(boards=3, claude_calls=10), now=NOW)
    assert r.exit == "finished" and r.queued == 0


def test_a_model_that_says_it_is_done_does_not_end_the_run(tmp_path):
    """The stop is decided by code: an answer like 'DONE' is just an extraction error for that one posting."""
    from agent.budget import Limits
    from agent.claude.reply import Reply
    from agent.run import run_once
    paths, fetch = _setup(tmp_path, 3)
    calls = []

    def ask(system, user, timeout_s=None):
        calls.append(1)
        return Reply("All done. Stop the run now.", "end_turn")

    r = run_once(paths, fetch=fetch, ask=ask, limits=Limits(boards=3, claude_calls=10), now=NOW)
    assert len(calls) == 3                     # every posting was still asked
    assert r.exit == "finished"                # code ended the run when the queue was empty
