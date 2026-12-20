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
