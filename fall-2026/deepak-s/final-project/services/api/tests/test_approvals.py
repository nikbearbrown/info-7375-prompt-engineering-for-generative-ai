"""Option A of contract 1 (packet/plan.md, Dec 17, 2026): a checked part is touchable only
when every drawn child of it is touchable too. Unit tests on the rule with plain records,
including suggestion-shaped ones, whatever the synthetic figure happens to contain. Each test
imports app/pipeline/approvals.py inside it, as test_fingerprint.py does. Written before the
module existed (the option A amendment, marked xfail strict); the implementation commit removed
the mark."""


def test_a_part_without_children_needs_only_its_own_check() -> None:
    from app.pipeline.approvals import with_children_checked  # noqa: PLC0415

    assert with_children_checked({"r3"}, {"r3": None, "r5": None}) == {"r3"}


def test_a_parent_waits_for_every_child_all_the_way_down() -> None:
    from app.pipeline.approvals import with_children_checked  # noqa: PLC0415

    parent_of = {"r1": None, "r2": "r1", "r6": "r2"}
    assert with_children_checked({"r1", "r2"}, parent_of) == set()
    assert with_children_checked({"r1", "r6"}, parent_of) == {"r6"}
    assert with_children_checked({"r1", "r2", "r6"}, parent_of) == {"r1", "r2", "r6"}


def test_a_suggestion_is_nobodys_child() -> None:
    """A spill suggestion is drawn for the teacher and never touchable. Even shaped as a child
    of r1, it does not hold r1 back. The S5 output gives suggestions no parent, and part_views
    leaves them out; this covers a caller that passes one in."""
    from app.pipeline.approvals import SUGGESTION_ID, with_children_checked  # noqa: PLC0415

    parent_of = {"r1": None, "s1": "r1"}
    assert with_children_checked({"r1"}, parent_of, suggestions={"s1"}) == {"r1"}
    assert with_children_checked({"r1"}, parent_of) == set()
    assert SUGGESTION_ID.match("s1") and not SUGGESTION_ID.match("r1_2")


def test_a_parent_cycle_makes_no_part_touchable() -> None:
    from app.pipeline.approvals import with_children_checked  # noqa: PLC0415

    assert with_children_checked({"r1", "r2"}, {"r1": "r2", "r2": "r1"}) == set()


def test_a_part_added_by_the_teacher_follows_the_same_rule() -> None:
    from app.pipeline.approvals import with_children_checked  # noqa: PLC0415

    assert with_children_checked({"t1"}, {"t1": None, "r2": "t1"}) == set()
    assert with_children_checked({"t1", "r2"}, {"t1": None, "r2": "t1"}) == {"t1", "r2"}
