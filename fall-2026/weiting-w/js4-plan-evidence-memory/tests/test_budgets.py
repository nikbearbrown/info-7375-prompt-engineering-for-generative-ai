"""PLAN.md section 4, after amendment A5."""

from __future__ import annotations


def test_the_fourteen_subprocesses_are_enumerated(plan, run_log):
    """A5, raised by A13: 2 servers + 3x2 in W1 + 3x2 in W2."""
    assert plan["budgets"]["subprocesses"] == 14
    observed = next(b for b in run_log["budgets"]
                    if b["budget"] == "subprocesses")
    assert observed["observed"] == 14
    assert observed["limit"] == 14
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
    assert 30e6 < b["observed"] < 70e6, b["observed"]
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


# -- A10: who may change a budget -----------------------------------------

def _git(*args):
    import subprocess
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True, cwd=root).stdout.strip()
    return subprocess.run(["git", *args], capture_output=True, text=True,
                          cwd=top or root)


PLAN_PATH = "fall-2026/weiting-w/js4-plan-evidence-memory/plan/plan.json"
REPORTS = "fall-2026/weiting-w/js4-plan-evidence-memory/reports/"


def test_every_budget_change_in_git_has_an_amendment():
    """PLAN.md 4.1, amendment A10.

    Walks every commit that touched plan/plan.json, compares the budgets
    block against the parent's, and for each commit that moved a budget
    asserts there is a predicted-effect file -- at that commit or at its
    parent -- that names the budget that moved.

    A budget that moves without a prediction is the thing section 4.1
    forbids, and prose cannot check it.
    """
    import json

    import pytest

    shas = _git("log", "--reverse", "--format=%H", "--", PLAN_PATH).stdout.split()
    if not shas:
        pytest.skip("not a git clone of the course repo")

    def budgets_at(sha, path=PLAN_PATH):
        out = _git("show", f"{sha}:{path}")
        if out.returncode != 0 or not out.stdout.strip():
            return None
        return json.loads(out.stdout).get("budgets")

    def predictions_at(sha):
        names = _git("ls-tree", "-r", "--name-only", sha, REPORTS).stdout.split()
        text = ""
        for n in names:
            if "-predicted-effect.txt" in n:
                text += _git("show", f"{sha}:{n}").stdout
        return text

    moved_commits = []
    for sha in shas:
        after = budgets_at(sha)
        before = budgets_at(f"{sha}^")
        if after is None:
            continue
        if before is None:                      # the block was created
            continue
        changed = [k for k in after if before.get(k) != after[k]]
        if not changed:
            continue
        moved_commits.append((sha, changed))
        text = predictions_at(sha) + predictions_at(f"{sha}^")
        for key in changed:
            assert key in text, (
                f"commit {sha[:8]} moved budget {key!r} "
                f"({before.get(key)} -> {after[key]}) and no "
                f"reports/a*-predicted-effect.txt at or before it names it")

    # A10's prediction 1: between one and three commits moved a budget
    assert 1 <= len(moved_commits) <= 3, [(s[:8], c) for s, c in moved_commits]


def test_no_step_can_change_a_budget():
    """No step may write plan.json, and no module mutates the budgets block."""
    import json
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    plan = json.loads((root / "plan" / "plan.json").read_text())
    from plan import caps as capsmod

    for s in plan["steps"]:
        for glob in s["permissions"]["write"]:
            assert not capsmod.match("plan/plan.json", glob), (s["id"], glob)

    # Reading a budget is what the runner is for; assigning to one is the
    # thing section 4.1 forbids. A regex cannot tell those apart -- the first
    # version of this test failed on runner.py's own
    # `plan["budgets"]["wall_seconds_total"]`, which is a read -- so it is an
    # ast walk over assignment targets.
    import ast

    def assigns_into_budgets(src: str) -> list[str]:
        bad = []
        for node in ast.walk(ast.parse(src)):
            targets = []
            if isinstance(node, ast.Assign):
                targets = node.targets
            elif isinstance(node, (ast.AugAssign, ast.AnnAssign)):
                targets = [node.target]
            for tgt in targets:
                cur, hit = tgt, False
                while isinstance(cur, ast.Subscript):
                    k = cur.slice
                    if isinstance(k, ast.Constant) and k.value == "budgets":
                        hit = True
                    cur = cur.value
                # Only the PLAN's budgets. `log["budgets"] = budget.report()`
                # in the runner writes the observed figures into the run log
                # and is not a limit changing -- the second version of this
                # test failed on exactly that line.
                root_is_plan = isinstance(cur, ast.Name) and cur.id == "plan"
                if hit and root_is_plan:
                    bad.append(ast.unparse(tgt))
        return bad

    for py in sorted((root / "plan").rglob("*.py")) + \
            sorted((root / "tools").glob("*.py")):
        bad = assigns_into_budgets(py.read_text())
        assert not bad, (py.name, bad)


def test_there_is_no_runtime_override_for_a_budget():
    """PLAN.md 4.1: no flag, no environment variable, no 'continue anyway'."""
    import re
    from pathlib import Path

    runner = (Path(__file__).resolve().parents[1] / "plan" / "runner.py").read_text()
    for forbidden in ("--no-budget", "--force", "--ignore-budget",
                      "continue-anyway", "SKIP_BUDGET"):
        assert forbidden not in runner
    assert not re.search(r"os\.environ\.get\(['\"].*BUDGET", runner)
