"""PLAN.md section 3: the permission table, and how weak it is."""

from __future__ import annotations

import pytest

from plan import caps as capsmod


# -- the glob matcher ------------------------------------------------------

@pytest.mark.parametrize("path,pattern,expected", [
    ("evidence/corpus.json", "evidence/*", True),
    ("evidence/fixtures/x.json", "evidence/*", False),      # * does not cross /
    ("evidence/fixtures/x.json", "evidence/fixtures/*", True),
    ("evidence/fixtures/x.json", "evidence/**", True),
    ("reports/run.md", "evidence/*", False),
    ("../js2-loop-tools-diff/evidence/raw/a.json",
     "../js2-loop-tools-diff/evidence/raw/*", True),
    ("../js3-filter-tool-score/data/x.json",
     "../js2-loop-tools-diff/evidence/raw/*", False),
    ("anything/at/all", "**", True),
])
def test_segment_matching(path, pattern, expected):
    assert capsmod.match(path, pattern) is expected


def test_star_not_crossing_a_slash_is_the_point():
    """A4(a) exists because of this: evidence/* did not match the fixture."""
    assert not capsmod.match("evidence/fixtures/handwritten-42-99.json",
                             "evidence/*")


# -- refusals --------------------------------------------------------------

def test_absolute_paths_are_refused():
    with pytest.raises(capsmod.PermissionDenied):
        capsmod.norm("/etc/passwd")


def test_climbing_two_levels_is_refused():
    with pytest.raises(capsmod.PermissionDenied):
        capsmod.norm("../../other-student/secrets.txt")


def test_climbing_one_level_is_allowed():
    assert capsmod.norm("../js3-filter-tool-score/x") == \
        "../js3-filter-tool-score/x"


def test_a_sneaky_relative_path_is_still_refused():
    with pytest.raises(capsmod.PermissionDenied):
        capsmod.norm("evidence/../../../etc/passwd")


def test_reading_outside_the_declaration_is_refused():
    c = capsmod.Caps(step="T", reads=("evidence/*",))
    with pytest.raises(capsmod.PermissionDenied) as exc:
        c.read_bytes("reports/run.md")
    assert "may not read" in str(exc.value)
    assert "T" in str(exc.value)


def test_writing_outside_the_declaration_is_refused():
    c = capsmod.Caps(step="T", writes=("reports/*",))
    with pytest.raises(capsmod.PermissionDenied):
        c.write_text("evidence/nope.json", "{}")


def test_spawning_an_undeclared_module_is_refused():
    c = capsmod.Caps(step="T", spawns=("workers.worker",))
    with pytest.raises(capsmod.PermissionDenied) as exc:
        c.spawn("planted.server")
    assert "may not spawn" in str(exc.value)


def test_every_step_is_refused_a_path_outside_its_declaration(plan):
    """PLAN.md 3's first backing test, over every step in the real plan."""
    for s in plan["steps"]:
        if s.get("human_gate"):
            continue
        c = capsmod.Caps(step=s["id"],
                         reads=tuple(s["permissions"]["read"]),
                         writes=tuple(s["permissions"]["write"]),
                         spawns=tuple(s["permissions"]["spawn"]))
        with pytest.raises(capsmod.PermissionDenied):
            c.write_text("PLAN.md", "overwritten")
        if "**" not in s["permissions"]["read"]:
            with pytest.raises(capsmod.PermissionDenied):
                c.read_bytes("../js1-contract-and-watch/README.md")


# -- budgets ---------------------------------------------------------------

def test_a_budget_stops_the_step_that_passes_it():
    b = capsmod.Budget(limits={"bytes_read": 10})
    c = capsmod.Caps(step="T", reads=("**",), budget=b)
    with pytest.raises(capsmod.BudgetExceeded) as exc:
        c.read_bytes("PLAN.md")
    assert "bytes_read" in str(exc.value)
    assert "T" in str(exc.value)


def test_the_budget_report_marks_a_line_as_near_the_limit():
    b = capsmod.Budget(limits={"tool_calls": 10})
    b.spend("tool_calls", 8, "T")
    row = next(r for r in b.report() if r["budget"] == "tool_calls")
    assert row["binding"] is True
    assert row["observed"] == 8
