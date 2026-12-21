"""make repair-demo (klaxon.demo.repair_demo, week 9, item 1), offline: the first piece's books in memory, the
repair proof, then make repair-apply's and make repair-undo's own code. A scripted terminal types the answers (a
scripted answer, not a person)."""

import json

from klaxon import money_repair
from klaxon.demo import repair_demo
from tests.agent.test_gate import ScriptedTerminal


def run(tmp_path, *typed, terminal="scripted"):
    said = []
    shown = ScriptedTerminal(*typed) if terminal == "scripted" else terminal
    code = repair_demo.main(lambda: shown, tmp_path, said.append)
    return code, "\n".join(said), shown


def plan_id(tmp_path):
    return json.loads((tmp_path / "repair-plan.json").read_text())["id"]


def test_the_demo_applies_then_undoes_the_plan_when_its_id_is_typed(tmp_path):
    from klaxon.checks import repair
    from klaxon.demo import duplicate_webhook

    expected = repair.make_plan(*(lambda r: (r.report, r.ledger.conn, r.provider))(duplicate_webhook.run("naive", 7)))
    code, said, shown = run(tmp_path, expected["id"], expected["id"])
    assert code == 0 and plan_id(tmp_path) == expected["id"]
    assert said.startswith(repair_demo.BANNER)
    assert "Before the repair: the money check FAILED" in said
    assert f"  A repair plan ({expected['id']}), proven on a copy of the ledger: reverse 1 posting (" in said
    assert "After the repair: the money check PASSED" in said
    assert ": 200, already_processed" in said  # the late copy, skipped
    assert "After the undo: the money check FAILED" in said
    events = [json.loads(line)["event"] for line in (tmp_path / money_repair.REPAIR_LOG).read_text().splitlines()]
    assert events[0] == "repair apply began" and "repair applied" in events and events[-1] == "repair undone"
    assert f"Type {expected['id']} to apply it. Anything else applies nothing: " in shown.shown


def test_anything_but_the_plans_id_applies_nothing_and_the_demo_ends(tmp_path):
    code, said, _ = run(tmp_path, "yes")
    assert code == 1 and said.endswith("Nothing was applied, so the demo ends here.")
    assert "After the repair" not in said


def test_without_a_terminal_the_demo_applies_nothing(tmp_path, capsys):
    code, said, _ = run(tmp_path, terminal=None)
    assert code == 2 and "After the repair" not in said
    assert "reads the answer from a terminal, and this process has none" in capsys.readouterr().err
