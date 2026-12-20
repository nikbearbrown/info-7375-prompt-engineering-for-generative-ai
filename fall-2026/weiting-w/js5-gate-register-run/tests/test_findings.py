"""The findings, pinned so they cannot quietly stop being true.

These tests assert defects rather than correct behaviour. That is deliberate: each one
is a claim made in APPROVAL.md, reports/evalset.md or the audit note, and a claim in a
document that no test holds is a claim that rots. If a defect is fixed, the right move
is to replace the test and record the amendment, not to edit the number.
"""

from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import js3path  # noqa: F401

from inherited import rule as inherited_rule
from jobfilter import pipeline
from jobfilter.corpus import Posting

PERSONA = json.loads(
    (ROOT.parent / "js3-filter-tool-score" / "data" / "resume.persona.json").read_text()
)
JS4 = ROOT.parent / "js4-plan-evidence-memory" / "evidence"


def _posting(**over) -> Posting:
    base = dict(identity="SEEDED:t", board="SEEDED:not-a-board", provider="SEEDED",
                posting_id="t", title="Backend Engineer", location="New York, NY",
                job_family="Engineering", url="SEEDED", body="backend engineer "
                "distributed systems api infrastructure python java databases",
                body_fields=(), raw={})
    base.update(over)
    return Posting(**base)


# --- the finding this whole assignment turns on --------------------------------

def test_the_location_gate_is_never_reached_when_the_family_gate_fails_first():
    """The defect, stated as precisely as it can be.

    `inherited_rule.judge` stops at the first failing gate, in the order
    G1, G2, G3, G4. JS3's amendment A1 then overrides the entire verdict whenever the
    failing gate is G3_job_family. The consequence is that `G4_location` is never
    evaluated for any posting whose job family is outside the old allow-list -- which,
    after A1 replaced that allow-list with a much shorter denylist, is most postings.
    """
    berlin = _posting(location="Berlin, Germany", job_family="Platform")
    verdict = inherited_rule.judge(berlin.for_rule(), PERSONA)

    assert verdict["verdict"] == "not_relevant"
    assert verdict["gate_failed"] == "G3_job_family", (
        "the inherited rule must stop at G3 for this posting; if it stops somewhere "
        "else the rest of this test is about a different thing"
    )

    decision = pipeline.decide(berlin, PERSONA)
    assert decision.bucket == "shortlisted", (
        "A1 lets the G3 failure through, and nothing downstream looks at location"
    )
    assert decision.gate_evidence == [], (
        "no gate evidence at all: G4 never ran, so it cited nothing"
    )


def test_the_location_gate_does_work_when_it_is_actually_asked():
    """The other column. The gate is not broken; it is unreached.

    Without this, the test above could be read as 'the location check is wrong',
    which would send someone to fix the wrong file.
    """
    berlin = _posting(location="Berlin, Germany", job_family="Software Engineering")
    verdict = inherited_rule.judge(berlin.for_rule(), PERSONA)
    assert verdict["gate_failed"] == "G4_location"
    assert pipeline.decide(berlin, PERSONA).bucket == "gated"


def test_two_of_the_four_shortlisted_postings_are_outside_the_personas_locations():
    """The proposal in APPROVAL.md §1.2, checked against the persona it claims to
    serve."""
    decisions = json.loads((JS4 / "decisions.json").read_text())["decisions"]
    shortlisted = [d for d in decisions if d["bucket"] == "shortlisted"]
    assert len(shortlisted) == 4

    def allowed(location: str) -> bool:
        loc = (location or "").casefold()
        return any(phrase in loc for phrase in PERSONA["locations_ok"])

    outside = sorted(d["location"] for d in shortlisted if not allowed(d["location"]))
    assert outside == ["London", "Stockholm"]
    assert all(d["gate_evidence"] == [] for d in shortlisted), (
        "all four carry empty gate evidence, which is how the defect shows"
    )


# --- the keyword-only and authorization findings ---------------------------------

def test_a_posting_that_refuses_sponsorship_is_proposed_anyway():
    """Evaluation case E6, pinned.

    Nothing in this repository reads a sponsorship statement, so a posting that says
    plainly it cannot sponsor is scored and proposed like any other. I predicted this
    would be skipped. It was not.
    """
    posting = _posting(
        identity="SEEDED:e6", title="Backend Engineer, Payments Platform",
        body="Design, build and maintain scalable backend services in Java, own API "
             "design and versioning, distributed systems, databases, infrastructure, "
             "Python. Please note: we are unable to provide visa sponsorship for "
             "this position.")
    assert pipeline.decide(posting, PERSONA).bucket == "shortlisted"


def test_the_corpus_contains_exactly_one_real_authorization_restriction():
    """This test began life asserting that the corpus contained **none**, which is
    what APPROVAL.md §5 case E6 claimed when it was written. The test failed on its
    first run and found two postings. The claim was wrong, and this is the corrected
    version; the correction is recorded in APPROVAL.md §10 and FRICTIONAL.md §2.

    What is actually there:

    * `ashby:b4366e7a...` -- 'Lead Counsel, Employment'. The phrase 'work
      authorization' appears because setting the company's sponsorship policy is the
      job's *duty*. It is not a restriction on the candidate. A keyword check reads
      it as one.
    * `lever:a3c9129a...` -- 'Markets Strategy & Operations Manager, SEA', Singapore.
      A genuine restriction: a valid right to work in Singapore is required and no
      visa sponsorship is available.

    Both are gated at `G1_title_block` -- 'Counsel' is not blocked but 'Lead' is, and
    'Manager' is -- so neither body is ever read by anything downstream. The
    authorization path has never been exercised on a posting that reaches scoring,
    which is why E6 still had to be SEEDED and why every work-authorization claim in
    JS4 came back `insufficient`.
    """
    corpus = {p["id"]: p for p in json.loads((JS4 / "corpus.json").read_text())["postings"]}
    decisions = {d["identity"]: d for d in
                 json.loads((JS4 / "decisions.json").read_text())["decisions"]}
    phrases = ("visa sponsorship", "unable to sponsor", "sponsorship is not",
               "no sponsorship", "work authorization", "authorized to work")
    hits = sorted(ident for ident, p in corpus.items()
                  if any(ph in (p.get("body") or "").casefold() for ph in phrases))

    assert hits == ["ashby:b4366e7a-d1e7-498b-8630-4dfea67caca0",
                    "lever:a3c9129a-2160-4f3b-a2b5-d07868074aa1"]

    # The one genuine restriction.
    real = corpus["lever:a3c9129a-2160-4f3b-a2b5-d07868074aa1"]["body"].casefold()
    assert "valid right to work in singapore" in real
    assert "unable to provide work visa sponsorship" in real

    # The false positive: a duty, not a requirement.
    counsel = corpus["ashby:b4366e7a-d1e7-498b-8630-4dfea67caca0"]["body"].casefold()
    assert "work authorization outside the u.s." in counsel
    assert "set and communicate the sponsorship policy" in counsel

    # Neither is ever read, because both are gated on the title.
    for ident in hits:
        assert decisions[ident]["bucket"] == "gated"
        assert decisions[ident]["gate_failed"] == "G1_title_block"
        assert decisions[ident]["score"] is None


def test_first_class_citizen_is_not_a_statement_about_citizenship():
    """Evaluation case E3's trap, in one assertion.

    A naive authorization check looking for the word 'citizen' matches this sentence,
    which is about Apache Iceberg.
    """
    corpus = {p["id"]: p for p in json.loads((JS4 / "corpus.json").read_text())["postings"]}
    body = corpus["lever:926149ab-6999-4058-b35d-41e302b70e05"]["body"]
    assert "first-class citizen" in body
    assert "citizen" in body.casefold()


# --- the attention budget has to be reachable ------------------------------------

def test_the_current_proposal_is_inside_the_attention_budget():
    from approval import gate
    path = ROOT / "proposal" / "proposal.json"
    if not path.exists():
        pytest.skip("proposal/proposal.json has not been built yet")
    items = json.loads(path.read_text())["items"]
    assert len(items) <= gate.ATTENTION_BUDGET


# --- the drift detector that was claimed and did not exist ----------------------

def test_js5_location_rule_agrees_with_js3s_own_rule():
    """`proposal/build.py` says the two copies "must be kept in step by hand, and
    tests/test_findings.py is what notices if they drift". A read-only review on
    2026-12-13 (finding 11) checked and found no such test anywhere in `tests/`. A
    documented safeguard standing in for an absent one is the same substitution the
    review found in REGISTER.md section 3.1, so this is the test the docstring named.

    It compares JS5's single copy against JS3's rule as reached through the gate, over
    locations chosen to hit each branch: an exact match, a substring match, a
    non-match, remote with and without a country, and empty.
    """
    from proposal.build import _location_passes_g4

    locations = [
        "New York, NY", "New York, NY (HQ)", "nyc", "Boston", "Massachusetts",
        "Stockholm", "London", "Berlin, Germany", "Singapore", "Amsterdam",
        "Remote - United States", "Remote", "Remote (EMEA)", "",
        "Multiple locations", "EMEA", "San Francisco", "united states",
    ]

    disagreements = []
    for location in locations:
        mine = _location_passes_g4(location)
        # JS3's answer, obtained by giving G4 a posting it will actually reach:
        # job_family in target_job_families means G3 passes and G4 runs.
        posting = _posting(location=location, job_family="Software Engineering")
        verdict = inherited_rule.judge(posting.for_rule(), PERSONA)
        theirs = verdict["gate_failed"] != "G4_location"
        if mine != theirs:
            disagreements.append((location, mine, theirs))

    assert disagreements == [], (
        "JS5's location rule and JS3's have drifted: "
        + "; ".join(f"{loc!r}: JS5 says {m}, JS3 says {t}"
                    for loc, m, t in disagreements)
    )


def test_the_drift_test_would_notice_a_drift():
    """The other column. A comparison that can only ever agree is not a comparison.

    This plants a disagreement by asking JS5's rule about a location the persona does
    not allow and asserting that JS3 refuses it too, so the mechanism above is shown
    to be capable of reporting a difference rather than merely passing.
    """
    from proposal.build import _location_passes_g4

    assert _location_passes_g4("Berlin, Germany") is False
    posting = _posting(location="Berlin, Germany", job_family="Software Engineering")
    assert inherited_rule.judge(posting.for_rule(), PERSONA)["gate_failed"] \
        == "G4_location"

    # And a location both accept, so the test above is not passing on all-False.
    assert _location_passes_g4("New York, NY") is True
    ok = _posting(location="New York, NY", job_family="Software Engineering")
    assert inherited_rule.judge(ok.for_rule(), PERSONA)["gate_failed"] is None
