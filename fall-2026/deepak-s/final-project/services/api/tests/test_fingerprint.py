"""The part fingerprint a teacher's check is bound to (INFO 7375 final project, Dec 17, 2026).

Contract: packet/plan.md, "Contract 1", "Part fingerprint". Unit tests on plain part records:
no SAM, no pipeline. Written before app/pipeline/approvals.py existed (commit 88b7173, marked
xfail strict), so each test imports it inside the test; the implementation commit removed the
mark.
"""

from typing import Any

SQUARE = [[0.0, 0.0], [40.0, 0.0], [40.0, 40.0], [0.0, 40.0]]
CORE = [[10.0, 10.0], [20.0, 10.0], [20.0, 20.0], [10.0, 20.0]]
CORE_FIXED = [[10.0, 10.0], [24.0, 10.0], [24.0, 22.0], [10.0, 22.0]]
SIDE = [[50.0, 0.0], [70.0, 0.0], [70.0, 20.0], [50.0, 20.0]]
BIG = [[-5.0, -5.0], [80.0, -5.0], [80.0, 50.0], [-5.0, 50.0]]


def part(pid: str, label: str, pieces: list[list[list[float]]], **kw: Any) -> Any:
    from app.pipeline.approvals import PartView  # noqa: PLC0415  the module comes later

    return PartView(
        id=pid,
        label=label,
        description=kw.get("description"),
        pieces=tuple(tuple(tuple(pt) for pt in poly) for poly in pieces),
        members=tuple(kw.get("members", ())),
        parent=kw.get("parent"),
    )


def prints(parts: list[Any]) -> dict[str, str]:
    from app.pipeline.approvals import fingerprints  # noqa: PLC0415  the module comes later

    out: dict[str, str] = fingerprints(parts)
    return out


def base() -> list[Any]:
    return [part("r1", "outer chamber", [SQUARE]), part("r3", "right chamber", [SIDE])]


def test_fingerprints_are_sha256_and_do_not_depend_on_input_order() -> None:
    a = prints(base())
    b = prints(list(reversed(base())))
    assert a == b
    assert all(len(v) == 64 and int(v, 16) >= 0 for v in a.values())
    assert a["r1"] != a["r3"]


def test_each_reviewed_field_changes_the_fingerprint() -> None:
    before = prints(base())["r1"]
    assert prints([part("r1", "outer room", [SQUARE])])["r1"] != before
    assert prints([part("r1", "outer chamber", [SQUARE], description="x")])["r1"] != before
    assert prints([part("r1", "outer chamber", [SQUARE], members=["r8"])])["r1"] != before
    assert prints([part("r1", "outer chamber", [SQUARE, SIDE])])["r1"] != before


def test_adding_a_child_changes_the_parent_and_not_a_bystander() -> None:
    before = prints(base())
    after = prints([*base(), part("r11", "inner core", [CORE], parent="r1")])
    assert after["r1"] != before["r1"]
    assert after["r3"] == before["r3"]


def test_a_child_outline_fix_changes_the_parent() -> None:
    child = part("r2", "inner core", [CORE], parent="r1")
    fixed = part("r2", "inner core", [CORE_FIXED], parent="r1")
    before = prints([*base(), child])
    after = prints([*base(), fixed])
    assert after["r1"] != before["r1"]  # r1 now speaks over a different area
    assert after["r2"] != before["r2"]
    assert after["r3"] == before["r3"]


def test_a_part_swallowed_by_a_new_parent_changes_too() -> None:
    """Deliberately conservative: r3's own outline and audible area did not change."""
    before = prints(base())
    big = part("r12", "whole figure", [BIG])
    beside = prints([*base(), big])  # a new part that is nobody's parent
    swallowed = prints(
        [
            part("r1", "outer chamber", [SQUARE], parent="r12"),
            part("r3", "right chamber", [SIDE], parent="r12"),
            big,
        ]
    )
    assert beside["r3"] == before["r3"]
    assert swallowed["r3"] != before["r3"]
    assert swallowed["r1"] != before["r1"]
