"""Step 1 title reading (D22 strict, D23 catalog + code normalization). SEEDED titles, written by
hand to cover the spellings that strict matching would otherwise cut by accident."""

import pytest

from agent.roles import expand
from agent.titles import first_match, load_catalog, normalize

TARGETS = ["software engineer", "backend", "site reliability engineer", "sre", "platform engineer"]


@pytest.mark.parametrize("title, hit", [
    ("Back-End Engineer", True),          # hyphen: back, end
    ("Back End Engineer", True),
    ("Backend Engineer", True),           # backend -> back end on both sides
    ("SWE, Payments", True),              # swe -> software engineer
    ("Engineer, Platform", True),         # word order free
    ("SRE II", True),
    ("Applied AI Engineer", False),       # not a target role: strict (D22)
    ("Network Engineer", False),
])
def test_spellings_of_one_role_read_the_same(title, hit):
    assert (first_match(title, TARGETS) is not None) == hit


def test_short_senior_is_caught_by_the_banned_word():
    """Before D23 'Sr. Software Engineer' passed: 'sr' was not the banned word 'senior'."""
    assert first_match("Sr. Software Engineer", ["senior"]) == "senior"
    assert normalize("Sr. SWE") == ["senior", "software", "engineer"]


def test_expand_adds_a_group_and_keeps_the_users_own_titles():
    cat = {"backend": ["backend", "api engineer"], "full stack": ["full stack"]}
    assert expand(["my own title", "backend"], ["backend"], cat) == ["my own title", "backend", "api engineer"]


def test_an_unknown_group_is_refused():
    with pytest.raises(SystemExit):
        expand([], ["not a group"], {"backend": ["backend"]})


def test_the_catalog_has_no_empty_group():
    cat = load_catalog()
    assert cat and all(isinstance(v, list) and v for v in cat.values())


@pytest.mark.parametrize("title", ["AI Systems Engineer", "Product Security Engineer"])
def test_wide_catalog_entries_do_not_let_other_kinds_of_work_in(title):
    """Word order is free, so an entry like 'systems engineer' would match 'AI Systems Engineer'.
    Such entries are left out of the catalog (D23); this keeps them out."""
    catalog_titles = [t for group in ("software engineering", "backend", "platform and infrastructure",
                                       "devops and sre") for t in load_catalog()[group]]
    assert first_match(title, catalog_titles) is None
