"""Tests for the modules copied from JS1-JS5 into agent/ (GATE §7, §3 budget counters).

Why new tests instead of copying the old ones: the old tests drive the whole JS2 pipeline, which
the final project does not copy. These check the same promises on the copied code alone, so a
broken copy (a wrong import path, a missing file) shows up here before the new steps use it.
Samples in tests/samples/ are real board responses saved on 2026-11-08 (JS2 Step 3c).
"""

import json
from pathlib import Path

import pytest

from agent.boards import ADAPTERS
from agent.budget import Budget, Limits
from agent.common.errors import WatchError
from agent.common.net import _CheckedRedirects
from agent.common.paths import Paths
from agent.common.policy import Policy, PolicyError

SAMPLES = Path(__file__).parent / "samples"


@pytest.fixture
def policy(tmp_path):
    return Policy.for_run(Paths(out=tmp_path, repo=tmp_path))


# ---- network allow-list ---------------------------------------------------------------------

@pytest.mark.parametrize("url", [
    "https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true",
    "https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true",
])
def test_board_hosts_are_allowed(policy, url):
    policy.check_url(url)


@pytest.mark.parametrize("url, why", [
    ("http://boards-api.greenhouse.io/v1/boards/stripe/jobs", "plain http"),
    ("https://www.linkedin.com/jobs", "host not on the allow-list"),
    ("https://boards-api.greenhouse.io@evil.example/jobs", "user-name trick"),
    ("https://boards-api.greenhouse.io:8443/v1/boards/stripe/jobs", "other port"),
    ("https://api.anthropic.com/v1/messages", "Claude API only when Claude runs through the API"),
])
def test_everything_else_is_refused(policy, url, why):
    with pytest.raises(PolicyError):
        policy.check_url(url)


def test_claude_api_host_is_added_only_for_the_api_line(tmp_path):
    Policy.for_run(Paths(out=tmp_path, repo=tmp_path), claude_via="api").check_url("https://api.anthropic.com/v1/messages")


def test_a_redirect_to_a_refused_host_is_never_followed(policy):
    handler = _CheckedRedirects(policy)
    with pytest.raises(PolicyError):
        handler.redirect_request(None, None, 302, "Found", {}, "https://evil.example/steal")


# ---- files ----------------------------------------------------------------------------------

def test_writing_outside_the_run_folders_is_refused(policy, tmp_path):
    with pytest.raises(PolicyError):
        policy.check_write(tmp_path / "personas" / "aarav-patel.resume.json")


def test_an_existing_run_record_is_not_overwritten_without_a_yes(policy, tmp_path):
    old = tmp_path / "runs" / "2026-12-19T000000Z" / "cards.json"
    old.parent.mkdir(parents=True)
    old.write_text("[]")
    with pytest.raises(PolicyError):
        policy.check_write(old)


# ---- board adapters on saved real responses ---------------------------------------------------

@pytest.mark.parametrize("ats", sorted(ADAPTERS))
def test_every_place_the_board_lists_is_read_once(ats):
    """Rule step 2 looks for a US place anywhere in the location (JS2 D7)."""
    sample = (SAMPLES / f"{ats}.json").read_bytes()
    expect = json.loads((SAMPLES / f"{ats}.expect.json").read_text())
    postings = {p.id: p for p in ADAPTERS[ats].parse(sample)}
    for e in expect["postings"]:
        assert sorted(postings[e["id"]].location.split("; ")) == sorted(e["places"]), e["why"]


@pytest.mark.parametrize("ats", sorted(ADAPTERS))
def test_a_response_of_the_wrong_shape_is_an_error_not_zero_jobs(ats):
    with pytest.raises(WatchError):
        ADAPTERS[ats].parse(b'{"no_jobs_here": []}')


# ---- budget counters --------------------------------------------------------------------------

def test_budget_stops_at_each_limit():
    now = [0.0]
    b = Budget(Limits(boards=2, requests=3, seconds=10.0), clock=lambda: now[0])
    b.start_board(); b.start_board()
    assert b.stops_board() == "boards"
    b2 = Budget(Limits(boards=9, requests=1, seconds=10.0), clock=lambda: now[0])
    b2.start_request()
    assert b2.stops_request() == "requests"
    b3 = Budget(Limits(seconds=10.0), clock=lambda: now[0])
    now[0] = 11.0
    assert b3.stops_request() == "seconds"
