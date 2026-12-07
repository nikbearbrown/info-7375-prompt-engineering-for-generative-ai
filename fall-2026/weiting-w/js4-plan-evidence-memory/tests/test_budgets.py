"""PLAN.md section 4, after amendment A5."""

from __future__ import annotations


def test_the_twelve_subprocesses_are_enumerated(plan, run_log):
    """A5: 2 servers + 2x2 workers in W1 + 3x2 workers in W2."""
    assert plan["budgets"]["subprocesses"] == 12
    observed = next(b for b in run_log["budgets"]
                    if b["budget"] == "subprocesses")
    assert observed["observed"] == 12
    assert observed["limit"] == 12
    assert observed["binding"] is True, "no margin, by design"


def test_wall_seconds_total_is_the_sum_of_the_steps(run_log):
    """A5 defect 3: this line used to report 0 for the whole run."""
    total = next(b for b in run_log["budgets"]
                 if b["budget"] == "wall_seconds_total")["observed"]
    steps = sum(s["seconds"] for s in run_log["steps"])
    assert total > 0
    assert abs(total - steps) < 1.0


def test_no_budget_was_exceeded(run_log):
    for b in run_log["budgets"]:
        assert b["observed"] <= b["limit"], b


def test_bytes_read_is_well_under_the_raised_limit(run_log):
    """reports/a5-observed.txt: the prediction was 38-60 MB and it was wrong.

    Pinned at the observed figure so that if a later change makes the program
    read four times as much, this test says so rather than the limit
    absorbing it silently.
    """
    b = next(b for b in run_log["budgets"] if b["budget"] == "bytes_read")
    assert 30e6 < b["observed"] < 40e6
    assert b["limit"] == 128 * 1024 * 1024
    assert b["binding"] is False


def test_the_two_structural_budgets_are_zero(run_log):
    for name in ("network_connections", "model_calls"):
        b = next(b for b in run_log["budgets"] if b["budget"] == name)
        assert b["limit"] == 0 and b["observed"] == 0


def test_tool_calls_is_two_servers_worth(run_log):
    """24 scored postings plus 5 probes, times two servers, is 58... not 56.

    It is 56 because `resources/list` is not a tools/call and so is not
    counted against the tool-call budget: 24 + 4 = 28 per server. Written
    down here because 58 is the number I expected and the budget counts what
    the name says it counts.
    """
    b = next(b for b in run_log["budgets"] if b["budget"] == "tool_calls")
    assert b["observed"] == 56 == 2 * (24 + 4)


def test_p7_the_step_duration_covers_the_subprocess_lifetime(run_log):
    """Premortem P7: a Popen the step does not wait for would make the two
    tool-server steps come in under budget while actually taking longer.

    tools/drive.py waits for the child in __exit__, inside the step, so the
    measured step duration must be at least the child's own lifetime.
    """
    for sid in ("T1", "T2"):
        step = next(s for s in run_log["steps"] if s["id"] == sid)
        child = step["summary"]["child_seconds"]
        assert step["seconds"] >= child, (sid, step["seconds"], child)
        assert step["seconds"] - child < 0.5, \
            "the step is doing much more than the child; check what"
