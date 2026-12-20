"""CONTRACT.md section 11: a model may choose the next step, only from legal moves."""
import pytest

from stringwatch.driver import ReplayDriver
from stringwatch.loop import Agent, Budget
from tests.conftest import add_script

BIG = Budget(200, 100, 10, 120, driver_calls=30)


def run(project, tmp_path, picks, budget=BIG):
    agent = Agent(project, tmp_path / "out", budget=budget, driver=ReplayDriver(picks))
    return agent, agent.run()


def driver_steps(agent):
    return [t for t in agent.trace if t["tool"] == "driver"]


def test_driver_chooses_the_order_of_scripts(project, tmp_path):
    add_script(project, 'animator.SetTrigger("Jmup");', "A.cs")
    # moves at first choice: read A.cs, read PlayerController.cs, stop -> pick the second
    agent, s = run(project, tmp_path, [1, 0, 0])
    assert s.exit == "done"
    assert s.scripts_checked == ["Assets/Scripts/PlayerController.cs", "Assets/Scripts/A.cs"]


def test_early_stop_is_refused_and_recorded(project, tmp_path):
    agent, s = run(project, tmp_path, [1, 0, 0])        # 1 = stop while a script is unread
    first = driver_steps(agent)[0]["result"]
    assert first["refused"].startswith("stop refused")
    assert s.exit == "done"


def test_a_move_not_on_the_list_is_refused(project, tmp_path):
    agent, s = run(project, tmp_path, [7, 0, 0])
    assert "not on the list" in driver_steps(agent)[0]["result"]["refused"]
    assert s.exit == "done"


def test_three_refusals_in_a_row_stop_the_run(project, tmp_path):
    agent, s = run(project, tmp_path, [9, 9, 9])
    assert s.exit == "refused" and "3 refused choices" in s.exit_detail
    assert (tmp_path / "out" / "report.json").exists()      # partial report still written


def test_driver_calls_have_a_budget(project, tmp_path):
    agent, s = run(project, tmp_path, [0, 0, 0], Budget(200, 100, 10, 120, driver_calls=1))
    assert s.exit == "budget" and "driver-call" in s.exit_detail


def test_the_driver_cannot_reach_a_file_outside_the_list(project, tmp_path):
    agent = Agent(project, tmp_path / "out", budget=BIG, driver=ReplayDriver([0, 0]))
    agent.run()
    paths = [m.get("path") for t in driver_steps(agent) for m in t["args"]["moves"]]
    assert all(p is None or p.startswith("Assets/") for p in paths)


def test_the_driver_is_sent_no_code(project, tmp_path):
    add_script(project, 'animator.SetTrigger("SECRET_NAME");', "A.cs")
    seen = []

    class Spy(ReplayDriver):
        def choose(self, observation, moves):
            seen.append(repr((observation, moves)))
            return super().choose(observation, moves)

    Agent(project, tmp_path / "out", budget=BIG, driver=Spy([0, 0, 0])).run()
    assert seen and not any("SECRET_NAME" in x for x in seen)


def test_a_network_failure_stops_cleanly_with_a_report(project, tmp_path):
    import urllib.error

    class Broken(ReplayDriver):
        name = "broken"

        def choose(self, observation, moves):
            raise urllib.error.URLError("certificate verify failed")

    agent = Agent(project, tmp_path / "out", budget=BIG, driver=Broken([]))
    s = agent.run()
    assert s.exit == "model_unavailable" and "certificate" in s.exit_detail
    assert (tmp_path / "out" / "report.json").exists()


def test_parse_choice_reads_a_cut_off_answer():
    from stringwatch.driver import parse_choice
    assert parse_choice('{"move": 0, "why": "Two scripts are still unread and no rep')[0] == 0
    assert parse_choice('{"move": 2, "why": "ok"}') == (2, "ok")
    assert parse_choice("I think we should stop")[0] is None


def test_a_boolean_is_not_a_move_number():
    # review finding 19: True is an int in Python
    from stringwatch.driver import parse_choice
    assert parse_choice('{"move": true, "why": "x"}')[0] is None


def test_a_redirect_from_the_model_endpoint_is_refused():
    # review finding 9: the key must not follow a redirect to another host
    import urllib.error
    import urllib.request
    from stringwatch.claude import _NoRedirect
    req = urllib.request.Request("https://api.anthropic.com/v1/messages")
    with pytest.raises(urllib.error.HTTPError):
        _NoRedirect().redirect_request(req, None, 302, "Found", {}, "https://evil.example/")
