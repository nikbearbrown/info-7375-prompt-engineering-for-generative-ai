"""agent.loop: stop conditions, budget, permission policy, state and trace. No network: `get` is faked."""
from __future__ import annotations

import json

import pytest

from agent import loop as L
from tests.conftest import seeded_root

REAL_NOW = "2026-12-17T10:00:00Z"   # injected clock; bundled Nov-30 evidence is stale here


@pytest.fixture
def root(tmp_path):
    return seeded_root(tmp_path)


def make(root, **kw):
    kw.setdefault("utc_now", lambda: REAL_NOW)
    return L.Loop(root=root, **kw)


def state(root):
    return json.loads((root / "output" / "loop_state.json").read_text())


def trace(root):
    return [json.loads(x) for x in (root / "output" / "loop_trace.jsonl").read_text().splitlines()]


def live_get(calls):
    def get(url, timeout):
        calls.append(url)
        return 200, json.dumps({"id": url.rsplit("/", 1)[-1]}).encode()
    return get


# ---------------------------------------------------------------- stop conditions

def test_stop_file_stops_before_any_action(root):
    (root / "STOP").write_text("")
    res = make(root).run()
    assert res["status"] == "incomplete" and "STOP" in res["reason"] and res["runs_done"] == []
    assert state(root)["status"] == "incomplete" and state(root)["iteration"] == 0
    assert [t["kind"] for t in trace(root)] == ["observation", "decision", "stop"]


def test_request_budget_exhaustion(root):
    calls = []
    res = make(root, live=True, get=live_get(calls), budget=L.Budget(max_requests=5)).run()
    assert res["status"] == "budget_exhausted" and len(calls) == 5 and res["requests_made"] == 5
    assert state(root)["status"] == "budget_exhausted" and state(root)["queue_remaining"][0] == "real"
    assert not (root / "output" / "audit.jsonl").exists()     # partial evidence never reaches the gate


def test_time_budget_exhaustion(root):
    t = iter(range(0, 10_000, 30))                             # each clock read advances 30 s
    res = make(root, live=True, get=live_get([]), budget=L.Budget(clock=lambda: next(t))).run()
    assert res["status"] == "budget_exhausted" and "time budget" in res["reason"]


def test_already_exhausted_budget_is_observed_before_acting(root):
    b = L.Budget(max_requests=0)
    res = make(root, budget=b).run()
    assert res["status"] == "budget_exhausted" and res["runs_done"] == []


def test_offline_loop_finishes_three_runs(root):
    calls = []
    res = make(root, get=live_get(calls)).run()
    assert res["status"] == "finished" and calls == [] and res["requests_made"] == 0
    real, seeded, changed = res["runs_done"]
    assert real["run"] == "real" and real["proposal_fingerprint"] is None and not real["evidence_fresh"]
    assert real["supervised"]["effective"] == "defer"
    assert seeded["observed"] == "approve" and seeded["as_expected"] and seeded["written"]
    assert changed["observed"] == "refused_by_gate" and 1 in changed["failed_rules"] and changed["as_expected"]
    assert changed["written"] == []
    s = state(root)
    assert s["status"] == "finished" and s["queue_remaining"] == [] and len(s["runs_done"]) == 3
    assert trace(root)[-1]["kind"] == "stop" and trace(root)[-1]["status"] == "finished"


def test_max_iterations_leaves_loop_incomplete(root):
    res = make(root, max_iterations=1).run()
    assert res["status"] == "incomplete" and len(res["runs_done"]) == 1
    assert state(root)["queue_remaining"] == ["eval_seeded", "eval_changed"]


def test_tool_error_stops_with_error(root):
    (root / "inputs" / "js4" / "liveness_results.json").unlink()
    res = make(root).run()
    assert res["status"] == "error" and "real" in res["reason"]
    assert state(root)["status"] == "error"


def test_live_real_run_uses_fresh_liveness_and_never_writes_approvals(root):
    calls = []
    res = make(root, live=True, get=live_get(calls)).run()
    assert res["status"] == "finished" and len(calls) == 47 and res["requests_made"] == 47
    real = res["runs_done"][0]
    assert real["evidence_fresh"] and real["liveness"].startswith("output/loop/")
    assert real["supervised"]["effective"] in ("defer", "refused_by_gate") and real["supervised"]["written"] == []
    assert not (root / "approvals").exists()


def test_exit_codes():
    assert L.EXIT_CODES == {"finished": 0, "incomplete": 1, "error": 2, "budget_exhausted": 3}


# ---------------------------------------------------------------- permission policy

def test_policy_refuses_writes_outside_output(root):
    p = L.Policy(root / "output")
    p.check_write(root / "output" / "x" / "y.json")
    for bad in (root / "approvals" / "a.json", root / "README.md", root / "output" / ".." / "x.json"):
        with pytest.raises(L.PolicyViolation):
            p.check_write(bad)
    with pytest.raises(L.PolicyViolation):
        L.FileWriter(p).write_json(root / "approvals" / "a.json", {})
    assert not (root / "approvals").exists()


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH"])
def test_policy_refuses_non_get(method):
    with pytest.raises(L.PolicyViolation):
        L.Policy(L.REPO / "output").check_request(method, "https://api.lever.co/v0/postings/spotify/x")


@pytest.mark.parametrize("url", ["http://api.lever.co/x", "https://example.com/x",
                                 "https://user:pw@api.lever.co/x", "https://api.lever.co:8443/x"])
def test_policy_refuses_other_hosts_and_credentials(url):
    with pytest.raises(L.PolicyViolation):
        L.Policy(L.REPO / "output").check_request("GET", url)


def test_policy_refuses_login_headers():
    for h in ("Authorization", "Cookie"):
        with pytest.raises(L.PolicyViolation):
            L.Policy(L.REPO / "output").check_request("GET", "https://api.lever.co/x", {h: "x"})
