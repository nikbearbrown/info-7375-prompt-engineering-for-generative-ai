"""The loop (CONTRACT.md section 4), driven by fake models: no real model is called."""
import json
from citeline.budget import Budget
from citeline.loop import run_loop

LOG = "GET /orders 504 upstream timeout\ndb: query took 31000 ms\n"
KEY = {"cause": "db_slow", "decisive_lines": [2], "symptom_lines": [1], "split": "dev", "kind": "hard"}
GOOD = json.dumps({"cause": "db_slow", "cited_lines": [2], "reason": "slow query"})


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


def incidents(n):
    return [{"id": f"inc-{i:02d}", "log_text": LOG, "key": KEY} for i in range(n)]


def test_three_runs_per_incident_then_completed(tmp_path):
    calls = []
    out = run_loop(incidents(2), lambda p: calls.append(p) or GOOD, Budget(clock=Clock()), tmp_path / "results")
    assert out["stop_reason"] == "completed" and out["calls"] == 6 and len(calls) == 6
    assert all(len(r) == 3 for r in out["incidents"].values())


def test_prompt_contains_numbered_log_lines(tmp_path):
    seen = []
    run_loop(incidents(1), lambda p: seen.append(p) or GOOD, Budget(clock=Clock()), tmp_path / "results")
    assert "2: db: query took 31000 ms" in seen[0]


def test_one_retry_after_a_broken_answer(tmp_path):
    replies = iter(["not json", GOOD, GOOD, GOOD])
    out = run_loop(incidents(1), lambda p: next(replies), Budget(clock=Clock()), tmp_path / "results")
    runs = out["incidents"]["inc-00"]
    assert out["calls"] == 4 and runs[0]["retries"] == 1 and runs[0]["contract_broken"] is False


def test_at_most_one_retry(tmp_path):
    out = run_loop(incidents(1), lambda p: "not json", Budget(clock=Clock()), tmp_path / "results")
    runs = out["incidents"]["inc-00"]
    assert out["calls"] == 6                                   # 3 runs x (1 call + 1 retry)
    assert all(r["contract_broken"] and r["retries"] == 1 for r in runs)


def test_call_budget_stops_the_loop_before_the_next_call(tmp_path):
    calls = []
    out = run_loop(incidents(20), lambda p: calls.append(p) or GOOD, Budget(max_calls=40, clock=Clock()), tmp_path / "results")
    assert out["stop_reason"] == "budget_calls" and len(calls) == 40


def test_time_budget_stops_the_loop(tmp_path):
    c = Clock()

    def slow(p):
        c.t += 400
        return GOOD
    out = run_loop(incidents(5), slow, Budget(max_seconds=900, clock=c), tmp_path / "results")
    assert out["stop_reason"] == "budget_time" and out["calls"] == 3


def test_every_call_is_traced_inside_results(tmp_path):
    out = run_loop(incidents(1), lambda p: GOOD, Budget(clock=Clock()), tmp_path / "results")
    lines = (tmp_path / "results" / "trace.jsonl").read_text().splitlines()
    assert len(lines) == out["calls"] == 3
    rec = json.loads(lines[0])
    assert rec["incident"] == "inc-00" and rec["raw"] == GOOD
    assert (tmp_path / "results" / "summary.json").exists()


def test_checker_runs_on_each_answer(tmp_path):
    out = run_loop(incidents(1), lambda p: GOOD, Budget(clock=Clock()), tmp_path / "results")
    assert all(r["check"]["passed"] for r in out["incidents"]["inc-00"])
