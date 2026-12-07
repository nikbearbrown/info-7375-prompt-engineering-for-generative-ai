"""The claim this whole folder rests on, checked against git.

PLAN.md and workers/premortem.md are only worth anything if they really were
committed before the code. That is checkable, so it is checked here rather
than asserted in a README.

This file also pins the failure tools/check_commit_boundaries.py found: three
of the six amendment document commits carry code, and their messages say
"No code in this commit". FRICTIONAL.md section 12. The test asserts the
failure is still exactly three commits, so that it cannot grow quietly and
cannot be quietly tidied away either.
"""

from __future__ import annotations

import pytest

from tools import check_commit_boundaries as cb


@pytest.fixture(scope="module")
def rows():
    out = cb.commits()
    if not out:
        pytest.skip("not a git clone of the course repo")
    return out


def test_the_gate_commit_is_first_and_contains_the_plan_alone(rows):
    first = rows[0]
    assert "freeze the plan" in first["subject"]
    assert first["files"] == [".gitignore", "PLAN.md"]
    assert first["code"] == []


def test_the_premortem_is_second_and_contains_the_premortem_alone(rows):
    second = rows[1]
    assert "premortem" in second["subject"]
    assert second["files"] == ["workers/premortem.md"]
    assert second["code"] == []


def test_no_code_existed_in_this_folder_before_the_premortem(rows):
    """The only thing that makes a premortem a premortem."""
    for r in rows[:2]:
        assert r["code"] == [], r["subject"]


def test_the_first_code_commit_comes_third(rows):
    third = rows[2]
    assert third["code"], third["subject"]
    assert "plan/runner.py" in third["code"]


def test_exactly_three_amendment_document_commits_carry_code(rows):
    """FRICTIONAL.md 12. Three commits say "No code in this commit" and lie.

    Not fixed by rewriting history: see FRICTIONAL.md 12 for why. Pinned at
    three so the number cannot move in either direction unnoticed.
    """
    lying = [r for r in rows if r["code"] and r["claims_no_code"]]
    assert len(lying) == 3
    assert sorted(r["subject"].split("--")[0].strip() for r in lying) == [
        "JS4: amendment A4", "JS4: amendment A5", "JS4: amendment A6",
    ]


def test_the_a1_a2_a3_document_commit_is_clean(rows):
    doc = next(r for r in rows if "amendments A1, A2, A3" in r["subject"])
    assert doc["code"] == []
    assert sorted(doc["files"]) == [
        "PLAN.md",
        "reports/a1-predicted-effect.txt",
        "reports/a2-predicted-effect.txt",
        "reports/a3-predicted-effect.txt",
    ]


def test_every_amendment_has_a_predicted_effect_file_committed(rows):
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    for n in range(1, 7):
        p = root / "reports" / f"a{n}-predicted-effect.txt"
        assert p.exists(), p
        assert "before the code" in p.read_text()


def test_the_predicted_effect_file_is_committed_before_its_code(rows):
    """Whatever else those three commits carried, the prediction came first."""
    def index_of_file(name):
        for i, r in enumerate(rows):
            if name in r["files"]:
                return i
        raise AssertionError(name)

    for n in range(1, 7):
        pred = index_of_file(f"reports/a{n}-predicted-effect.txt")
        obs = f"reports/a{n}-observed.txt"
        if any(obs in r["files"] for r in rows):
            assert pred < index_of_file(obs)


def test_the_checker_reports_failure_as_an_exit_code():
    assert cb.main(["--write"]) == 1
