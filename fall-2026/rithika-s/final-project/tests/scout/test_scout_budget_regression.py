"""Regression: the last admitted step must still act (bug found in the first fixture run).

The loop counted a step before acting, so its per-call budget check saw zero steps left
and silently skipped the final step's tool call. T5 only checks upper bounds, so it passed.
"""

from __future__ import annotations

from scout_helpers import read_trace
from scout_policies import AlwaysSearch

from arl.scout import Budget, ExitCode, run_scout


def test_every_admitted_step_runs_its_tool_call(tools, runs_root, by_case) -> None:
    q = by_case["F3_budget"]["question"]
    result = run_scout(
        q,
        policy=AlwaysSearch(),
        tools=tools,
        runs_root=runs_root,
        run_id="regress",
        budget=Budget(max_steps=3),
    )
    trace = read_trace(result.trace_path)
    searches = [x for x in trace if x["tool"] == "bm25_search"]
    assert result.exit_code is ExitCode.ABSTAIN_BUDGET
    assert result.steps == 3
    assert [x["step"] for x in searches] == [0, 1, 2]
    assert all(x["policy_verdict"] == "ALLOWED" for x in searches)


def test_call_over_tool_budget_is_traced_not_silent(tools, runs_root, by_case, passages) -> None:
    """A read batch cut short by max_tool_calls leaves a SKIPPED line in the trace."""
    from arl.scout import Decision

    class ReadFive:
        def decide(self, obs):
            return Decision("read", tool="read_passage", args={"pids": sorted(passages)[:5]})

    result = run_scout(
        by_case["F1_no_answer"]["question"],
        policy=ReadFive(),
        tools=tools,
        runs_root=runs_root,
        run_id="regress_skip",
        budget=Budget(max_steps=5, max_tool_calls=2),
    )
    trace = read_trace(result.trace_path)
    assert [x["policy_verdict"] for x in trace if x["tool"] == "read_passage"] == [
        "ALLOWED",
        "ALLOWED",
        "SKIPPED",
    ]
    assert result.tool_calls == 2
    assert result.exit_code is ExitCode.ABSTAIN_BUDGET
