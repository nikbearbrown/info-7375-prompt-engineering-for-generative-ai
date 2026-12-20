"""Independent checker (CONTRACT.md section 3)."""
from citeline.checker import check

KEY = {"cause": "db_slow", "decisive_lines": [9], "symptom_lines": [2, 3, 4], "split": "dev", "kind": "hard"}
ABL = {"cause": "insufficient_evidence", "decisive_lines": [], "symptom_lines": [2, 3, 4], "split": "heldout", "kind": "ablated"}
N = 12


def ans(cause, lines):
    return {"cause": cause, "cited_lines": lines, "reason": "r"}


def test_right_cause_citing_the_decisive_line_passes():
    r = check(ans("db_slow", [3, 9]), N, KEY)
    assert r["grounding"] and r["support"] and r["cause"] and r["passed"]
    assert r["abstention"] is None


def test_invented_line_fails_grounding():
    r = check(ans("db_slow", [9, 40]), N, KEY)
    assert r["grounding"] is False and r["passed"] is False


def test_line_zero_is_not_a_line():
    assert check(ans("db_slow", [0, 9]), N, KEY)["grounding"] is False


def test_right_cause_citing_only_symptoms_fails_support():
    """Professor's acceptance check: cite the cause, not the symptom."""
    r = check(ans("db_slow", [2, 3]), N, KEY)
    assert r["cause"] is True and r["support"] is False and r["passed"] is False


def test_symptom_named_as_cause_fails():
    """The premortem failure: blaming the downstream API."""
    r = check(ans("dependency_failure", [2, 3, 4]), N, KEY)
    assert r["cause"] is False and r["passed"] is False


def test_abstaining_on_an_answerable_incident_fails():
    r = check(ans("insufficient_evidence", []), N, KEY)
    assert r["cause"] is False and r["passed"] is False


def test_ablated_twin_requires_abstention():
    """Professor's acceptance check: remove the decisive line, require abstention."""
    good = check(ans("insufficient_evidence", []), N, ABL)
    assert good["abstention"] is True and good["passed"] is True and good["support"] is None
    bad = check(ans("db_slow", [2, 3]), N, ABL)
    assert bad["abstention"] is False and bad["passed"] is False


def test_abstention_citing_an_invented_line_still_fails_grounding():
    r = check(ans("insufficient_evidence", [99]), N, ABL)
    assert r["grounding"] is False and r["passed"] is False
