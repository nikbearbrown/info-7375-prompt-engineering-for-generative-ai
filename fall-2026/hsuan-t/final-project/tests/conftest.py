"""Shared fixtures for the contract tests (GATE.md).

Why here: every decide / quote-check test needs Aarav's profile, his résumé skills, the alias list
and a "passes everything" extraction to change one field of. Building them once keeps each test
down to the one fact it checks. All postings and extractions in these tests are SEEDED
(hand-written for the test), not live data.
"""

import copy
import json
from pathlib import Path

import pytest

from agent.common.posting import Posting

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def profile():
    return json.loads((ROOT / "personas" / "aarav-patel.profile.json").read_text())


@pytest.fixture(scope="session")
def resume_skills():
    resume = json.loads((ROOT / "personas" / "aarav-patel.resume.json").read_text())
    return [k for s in resume["skills"] for k in s["keywords"]]


@pytest.fixture(scope="session")
def aliases():
    return json.loads((ROOT / "data" / "skill_aliases.json").read_text())


# SEEDED posting text: every quote in GOOD_EXTRACTION below is copied from it word for word.
GOOD_TEXT = (
    "<p>About the role</p><p>Build payment APIs.</p>"
    "<h3>Requirements</h3><ul><li>2+ years of experience with Python</li>"
    "<li>Experience with SQL and PostgreSQL</li></ul>"
    "<h3>Nice to have</h3><ul><li>Experience with Go</li></ul>"
    "<p>The pay range for this role is $120,000 - $160,000.</p>"
)

GOOD_EXTRACTION = {
    "role_kind": {"value": "engineering", "quote": "Build payment APIs."},
    "required_skills": [
        {"skill": "Python", "alternatives": [], "quote": "2+ years of experience with Python"},
        {"skill": "SQL", "alternatives": [], "quote": "Experience with SQL and PostgreSQL"},
    ],
    "required_concepts": [],
    "preferred_skills": [{"skill": "Go", "quote": "Experience with Go"}],
    "years_required": {"years": 2, "quote": "2+ years of experience with Python"},
    "years_cap": None,
    "no_sponsorship": None,
    "salary_max": {"amount": 160000, "quote": "The pay range for this role is $120,000 - $160,000."},
}


def posting(title="Software Engineer, Payments", location="New York, NY, United States", content=GOOD_TEXT, pid=1):
    return Posting(id=pid, title=title, location=location, content=content)


def extraction(**changes):
    """GOOD_EXTRACTION with some fields replaced; a fresh copy every time."""
    e = copy.deepcopy(GOOD_EXTRACTION)
    e.update(changes)
    return e
