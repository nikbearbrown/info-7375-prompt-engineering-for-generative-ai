"""Title and text rules (APPROVAL.md 2.2, 7.2 T1-T25, 14 C9). Written before js5/gate.py existed.

Regression for the JS4 defect: JS4's worker_b had no "sr" and flagged two "Sr." titles and six
internships as entry_level_candidate.
"""
import json
from pathlib import Path

import pytest

from agent import gate

REPO = Path(__file__).resolve().parents[1]
TITLES = [p["title"] for p in json.loads((REPO / "inputs/js3/claim_labels.json").read_text(encoding="utf-8"))["postings"]]


@pytest.mark.parametrize("title,senior", [
    ("Sr. Machine Learning Engineer", True),                              # T1
    ("SR Data Engineer", True),                                           # T2
    ("Sr Data Scientist", True),                                          # T3
    ("Sr. Developer Advocate, AI and Machine Learning", True),            # T4 real
    ("Sr. Specialist Solutions Architect -AI&ML Engineer", True),         # T5 real
    ("Senior Staff Machine Learning Engineer - Content Platform", True),  # T6 real
    ("Srinivasan Platform Engineer", False),                              # T7
    ("Leading Data Engineer", False),                                     # T8
    ("Headless CMS Data Engineer", False),
    ("Principal Data Scientist", True),
    ("Engineering Manager, ML", True),
    ("Lead ML Engineer", True),
    ("Distinguished Engineer", True),
    ("Head of Data", True),
    ("Data Engineer", False),
])
def test_seniority_rule(title, senior):
    assert gate.is_senior(title) is senior


@pytest.mark.parametrize("title,intern", [
    ("Master's Machine Learning Engineer, Intern", True),   # T9 real
    ("PhD Data Scientist, Intern", True),                   # T10 real
    ("Machine Learning Internship", True),                  # T11
    ("Data Science Interns", True),                         # T12
    ("Internal Tools ML Engineer", False),                  # T13
    ("International Payments Data Scientist", False),       # T14
    ("INTERN - Data", True),
])
def test_internship_rule(title, intern):
    assert gate.is_internship(title) is intern


@pytest.mark.parametrize("title,coop", [
    ("Machine Learning Engineer, Co-op", True),             # T16
    ("Data Engineering Co op - Summer 2027", True),         # T17
    ("ML Coop Student", True),                              # T18
    ("CO-OP Data Scientist", True),                         # T19
    ("Cooperative AI Research Engineer", False),            # T20
    ("Co-operative Data Platform Engineer", False),         # T21
    ("Co-Operations Analytics Engineer", False),            # T22
    ("Cooper Data Scientist", False),                       # T23
    ("Scoop Platform ML Engineer", False),                  # T24
])
def test_coop_rule(title, coop):
    assert gate.is_coop(title) is coop


def test_T15_real_senior_and_intern_titles():
    senior = [t for t in TITLES if gate.is_senior(t)]
    intern = [t for t in TITLES if gate.is_internship(t)]
    assert len(senior) == 24 and len(intern) == 6
    assert not set(senior) & set(intern)
    assert "Sr. Developer Advocate, AI and Machine Learning" in senior
    assert "Sr. Specialist Solutions Architect -AI&ML Engineer" in senior


def test_T25_no_real_title_is_a_coop():
    assert not [t for t in TITLES if gate.is_coop(t)]


@pytest.mark.parametrize("text,hit", [
    ("Candidates must be authorized to work in the US without sponsorship.", True),
    ("We are unable to sponsor visas for this role.", True),
    ("US citizenship is required.", True),
    ("Must be a U.S. citizen.", True),
    ("Applicants must have authorization to work in the United States.", False),  # generic: unverified, not a skip (D5)
    ("We welcome applicants from all backgrounds; no matter where you come from.", False),
    ("Our focus citizen-science project", False),
    ("Bonus: sponsorship of conference talks", False),
])
def test_sponsorship_conflict_text(text, hit):
    assert gate.sponsorship_conflict(text) is hit


@pytest.mark.parametrize("text,hit", [
    ("An active Secret clearance required.", True),
    ("Must hold TS/SCI.", True),
    ("Ability to obtain a clearance.", True),
    ("Security clearance is a plus", False),   # ambiguous since C23 (the author's R9 decision): a flag, not a skip
    ("Clear communication and cleared expectations", False),
])
def test_clearance_text(text, hit):
    assert gate.clearance_required(text) is hit


def test_no_real_lever_text_matches_either_rule():
    from agent import evidence
    snap = evidence.load_snapshot(REPO)
    for p in snap.postings:
        assert not gate.sponsorship_conflict(p["text"]), p["id"]
        assert not gate.clearance_required(p["text"]), p["id"]
