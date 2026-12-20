"""CONTRACT.md section 5: the loop, its exits and its budget."""
import json

from stringwatch.loop import Agent, Budget
from tests.conftest import add_script

BIG = Budget(tool_calls=200, scripts=100, model_calls=10, seconds=120)


def run(project, tmp_path, budget=BIG, **kw):
    agent = Agent(project, tmp_path / "out", budget=budget, **kw)
    return agent, agent.run()


def test_done_when_every_script_is_checked(project, tmp_path):
    add_script(project, 'animator.SetTrigger("Jmup");')
    agent, s = run(project, tmp_path)
    assert s.exit == "done" and not s.queue
    assert len(s.scripts_checked) == 2
    assert [(f["name"], f["fix"]) for f in s.findings] == [("Jmup", "Jump")]


def test_stop_is_decided_by_the_agents_own_list(project, tmp_path):
    agent, s = run(project, tmp_path)
    assert agent.decide() is None and s.exit == "done"


def test_tool_call_budget_stops_with_a_partial_report(project, tmp_path):
    for i in range(5):
        add_script(project, 'animator.SetTrigger("Jump");', f"S{i}.cs")
    agent, s = run(project, tmp_path, Budget(6, 100, 10, 120))
    report = json.loads((tmp_path / "out" / "report.json").read_text())
    assert s.exit == "budget" and report["partial"] and report["scripts_not_checked"]


def test_script_budget(project, tmp_path):
    add_script(project, "", "A.cs")
    agent, s = run(project, tmp_path, Budget(200, 1, 10, 120))
    assert s.exit == "budget" and len(s.scripts_checked) == 1


def test_time_budget(project, tmp_path):
    ticks = iter(range(0, 10_000, 100))
    agent, s = run(project, tmp_path, Budget(200, 100, 10, 120), clock=lambda: next(ticks))
    assert s.exit == "budget" and "time" in s.exit_detail


def test_trace_records_every_step_and_the_exit(project, tmp_path):
    run(project, tmp_path)
    text = (tmp_path / "out" / "trace.jsonl").read_text()
    steps = [json.loads(line) for line in text.splitlines()]
    assert steps[0]["tool"] == "list_files"
    assert steps[-1] == {"step": len(steps), "tool": "stop", "args": {},
                         "result": {"exit": "done", "detail": ""}}


def test_the_unity_project_is_unchanged_after_a_run(project, tmp_path):
    add_script(project, 'animator.SetTrigger("Jmup");')
    before = {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
    run(project, tmp_path)
    after = {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
    assert before == after


def test_no_budget_flag_on_the_command_line():
    from stringwatch.cli import main
    import pytest
    with pytest.raises(SystemExit):
        main(["check", "x", "--out", "y", "--budget", "999"])
