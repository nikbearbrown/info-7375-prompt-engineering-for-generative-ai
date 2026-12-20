"""R9 policy (the author's decision D5, 2026-12-08): a generic work-authorization requirement is not, by
itself, evidence that an F-1 OPT candidate is ineligible. Explicitly incompatible requirements are rejected;
uncertain eligibility stays unverified and needs human review. Written before the gate change."""
import pytest

from agent import gate
from tests.conftest import FRESH_NOW, syn

GENERIC = [
    "Candidates must be authorized to work in the United States.",
    "Applicants must have authorization to work in the United States.",
    "Must be legally authorized to work in the US.",
    "Work authorization required.",
    "You must be eligible to work in the U.S.",
]
INCOMPATIBLE = [
    "Candidates must be authorized to work in the US without sponsorship.",
    "Must be authorized to work in the US now and in the future without sponsorship.",
    "Must be authorized to work in the US; we do not sponsor visas.",
    "We cannot sponsor visas now or in the future.",
    "Must be a U.S. citizen.",
    "U.S. citizenship required.",
]


@pytest.mark.parametrize("text", GENERIC)
def test_generic_work_authorization_is_ambiguous_not_a_conflict(text):
    assert gate.sponsorship_text(text) == "ambiguous"
    assert gate.sponsorship_conflict(text) is False


@pytest.mark.parametrize("text", INCOMPATIBLE)
def test_explicitly_incompatible_requirements_are_still_rejected(text):
    assert gate.sponsorship_text(text) == "conflict"


@pytest.mark.parametrize("text", GENERIC)
def test_generic_requirement_goes_to_human_review_flagged(text):
    r = gate.evaluate(syn(1, board="spotify", text=text, offers_sponsorship="supported", no_clearance="supported"),
                      now=FRESH_NOW, started_at="2026-12-01T09:00:00Z", gone_titles=set())
    assert r["outcome"] == "propose" and r["flags"] == ["sponsorship_unverified"]
    assert "ambiguous" in r["checks"]["E7"] and r["recommendation"]


@pytest.mark.parametrize("text", INCOMPATIBLE)
def test_incompatible_requirement_is_a_skip(text):
    r = gate.evaluate(syn(2, board="spotify", text=text), now=FRESH_NOW, started_at="2026-12-01T09:00:00Z",
                      gone_titles=set())
    assert (r["outcome"], r["reason"]) == ("skip", "sponsorship_conflict")


def test_generic_patterns_are_no_longer_hard_skip_patterns():
    assert not any("authoriz" in p for p in gate.SPONSORSHIP_PATTERNS)
