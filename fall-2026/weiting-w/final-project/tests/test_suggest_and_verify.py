"""CONTRACT.md sections 4 and 7."""
import pytest

from stringwatch.index import Index
from stringwatch.suggest import distance, suggest_rule, verify_fix


@pytest.fixture
def index():
    idx = Index()
    idx.names["animator_param"] = {"Jump", "Hit", "Hurt", "Speed", "AttackIndex"}
    return idx


def test_swap_costs_one():
    assert distance("Jmup", "Jump") == 1


@pytest.mark.parametrize("written,fix", [
    ("Jmup", "Jump"), ("speed", "Speed"), ("AttackIndexes", "AttackIndex"),
    ("Hut", None),          # tie between Hit and Hurt
    ("Dance", None),        # nothing within two edits
])
def test_rule(index, written, fix):
    assert suggest_rule("animator_param", written, index) == fix


def test_verifier_drops_a_fix_the_project_does_not_define(index):
    fix, reason = verify_fix("animator_param", "Jumping", index)
    assert fix is None and "not a defined" in reason


def test_verifier_drops_a_fix_of_another_kind(index):
    assert verify_fix("layer", "Jump", index)[0] is None


def test_verifier_drops_a_non_string(index):
    assert verify_fix("animator_param", ["Jump"], index)[0] is None


def test_a_fix_from_a_model_is_labelled_in_the_report(project, tmp_path):
    # review finding 11: a model fix is only checked to exist, so the report says whose it is
    from stringwatch.loop import Agent
    from tests.conftest import add_script
    add_script(project, 'animator.SetFloat("MoveSpeed", 1f);')
    Agent(project, tmp_path / "out", "replay", replay={"MoveSpeed": "Speed"}).run()
    assert "Speed (from replay; check it)" in (tmp_path / "out" / "report.md").read_text()
