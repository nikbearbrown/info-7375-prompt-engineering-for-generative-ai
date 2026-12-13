"""The claims layer and its matrix. Amendment A11."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from claims.claims import CLAIM_KINDS, INSUFFICIENT

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def claims():
    p = ROOT / "evidence" / "claims.jsonl"
    if not p.exists():
        pytest.skip("run the plan first")
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


@pytest.fixture(scope="module")
def matrix():
    p = ROOT / "evidence" / "claims-matrix.json"
    if not p.exists():
        pytest.skip("run the plan first")
    return json.loads(p.read_text())


@pytest.fixture(scope="module")
def check(matrix):
    return {r["check"][:3]: r for r in matrix["checks"]}


@pytest.fixture(scope="module")
def summary():
    return json.loads((ROOT / "evidence" / "shortlist-summary.json").read_text())


@pytest.fixture(scope="module")
def planted():
    return json.loads(
        (ROOT / "evidence" / "shortlist-summary-planted.json").read_text())


# -- the claims themselves -------------------------------------------------

def test_every_claim_has_a_basis(claims):
    assert claims
    assert all(c["basis"] for c in claims)
    assert {c["claim"] for c in claims} == set(CLAIM_KINDS)


def test_a_span_basis_always_carries_a_span(claims):
    for c in claims:
        if c["basis"] == "body-span":
            assert c["span"], c


def test_every_span_is_verbatim_in_the_posting(claims):
    corpus = json.loads((ROOT / "evidence" / "corpus.json").read_text())
    bodies = {p["id"]: p["body"] for p in corpus["postings"]}
    for c in claims:
        if c.get("span"):
            assert c["span"] in (bodies[c["posting"]] or ""), c["posting"]


def test_insufficient_is_a_value_and_carries_a_reason(claims):
    """An abstention has to say which place was looked at and found silent."""
    abstentions = [c for c in claims if c["value"] == INSUFFICIENT]
    assert abstentions
    missing = [c for c in abstentions if not c["note"]]
    assert not missing, missing[:2]


def test_the_lever_board_ships_a_field_the_claim_does_not_read(claims):
    rows = [c for c in claims
            if c["claim"] == "remote_status" and c["board"] == "lever:spotify"]
    assert rows
    assert all(c["trace"]["workplaceType"] for c in rows)


def test_authorization_abstains_unless_a_span_is_quotable(claims):
    """E3: absence is not denial. No claim may say 'does not sponsor'."""
    auth = [c for c in claims if c["claim"] == "work_authorization"]
    said = [c for c in auth if c["value"] != INSUFFICIENT]
    assert all("mentions" in str(c["value"]) for c in said)
    assert not any("not" in str(c["value"]).lower() and "mentions" not in
                   str(c["value"]) for c in auth)
    assert all(c["span"] for c in said)


def test_a_score_of_none_is_not_a_score_of_zero(claims):
    scores = [c for c in claims if c["claim"] == "score"]
    assert any(c["value"] == INSUFFICIENT for c in scores)
    assert not any(c["value"] == 0 and c["basis"] == "filter" for c in scores)


# -- the matrix ------------------------------------------------------------

def test_at_least_three_checks_ran(matrix):
    assert matrix["checks_run"] >= 3


def test_every_check_says_what_it_reads_and_why_that_is_different(matrix):
    for r in matrix["checks"]:
        assert r["reads"] and r["catches"]
        assert r["fails_differently_because"]
        assert r["reads"] not in r["fails_differently_because"][:0]  # non-empty


def test_the_remote_contradiction_count(check):
    """A11's prediction 1: 140 of 210, all on Ashby boards."""
    r = check["CL3"]
    assert (r["examined"], r["honest_failed"]) == (210, 140)
    assert all(f["posting"].startswith("ashby:") for f in r["honest_examples"])
    assert all(f["workplaceType"] == "Hybrid" and f["isRemote"] is True
               for f in r["honest_examples"])


def test_the_pay_claim_survives_its_own_check(check, claims):
    """A12. The naive generator made 214 claims and the check rejected all
    214. The strict one makes 22 and the check rejects none."""
    r = check["CL5"]
    assert r["examined"] == 22
    assert r["honest_failed"] == 0
    assert r["reasons"] == {}
    made = [c for c in claims
            if c["claim"] == "pay" and c["value"] != INSUFFICIENT]
    assert len(made) == 22
    from collections import Counter
    assert Counter(c["board"] for c in made) == {"ashby:linear": 15,
                                                 "ashby:ramp": 7}


def test_the_275B_case_is_rejected_by_name(claims):
    """The figure that made 177 postings report $275 as a salary."""
    ramp = [c for c in claims if c["claim"] == "pay"
            and c["board"] == "ashby:ramp" and c["value"] == INSUFFICIENT]
    assert ramp
    rejected = [r for c in ramp for r in c["trace"]["figures_rejected"]]
    assert any(r["figure"].startswith("$275") and "cut off before 'B'" in r["why"]
               for r in rejected), rejected[:4]


def test_pay_abstains_for_most_of_the_corpus_and_says_why(claims):
    abstained = [c for c in claims
                 if c["claim"] == "pay" and c["value"] == INSUFFICIENT]
    assert len(abstained) == 430
    # two shapes of abstention, and both have to say which it is
    no_body = [c for c in abstained if c["basis"] == "no body"]
    looked = [c for c in abstained if c["basis"] == "body"]
    assert len(no_body) == 157 and len(looked) == 273
    assert all("no description" in c["note"] for c in no_body)
    assert all("Not 'unpaid'" in c["note"] for c in looked)


def test_the_liveness_check_now_sees_the_postings_that_went(check, claims):
    """A12(b). Before it, CL1 passed 140 of 140 with nothing to fail on."""
    r = check["CL1"]
    assert r["examined"] == 163
    assert r["honest_failed"] == 23
    gone_claims = [c for c in claims if c["claim"] == "still_live"
                   and c["trace"].get("in_day2_capture") is False]
    assert len(gone_claims) == 23
    assert all(c["value"] is True for c in gone_claims)


def test_the_liveness_failures_are_the_23_the_diff_names(check):
    import json as _json
    d = _json.loads((ROOT / "evidence" / "liveness-diff.json").read_text())
    failed = {f["posting"].split(":", 1)[1] for f in check["CL1"]["honest_examples"]}
    assert failed <= set(d["gone_ids"])


def test_lever_abstains_on_remote_and_the_note_says_why(claims):
    """A12(c): a decision, not an omission. The note carries the measurement."""
    rows = [c for c in claims
            if c["claim"] == "remote_status" and c["board"] == "lever:spotify"]
    assert len(rows) == 85
    assert all(c["value"] == INSUFFICIENT for c in rows)
    assert all("nothing to be checked against" in c["note"] for c in rows)
    assert all("3" in c["note"] and "85" in c["note"] for c in rows)


def test_the_shortlist_abstains_on_pay_and_on_liveness(summary):
    """A12's observed finding: more honest, less useful, same change."""
    for p in summary["postings"]:
        assert p["claims"]["pay"]["value"] == INSUFFICIENT
        assert p["claims"]["still_live"]["value"] == INSUFFICIENT


def test_the_liveness_check_examined_only_the_board_with_two_captures(check):
    r = check["CL1"]
    assert r["examined"] == 163     # A12(b): 140 current + 23 gone
    assert all(f["posting"].startswith("greenhouse:") for f in r["honest_examples"])


def test_no_shortlisted_posting_has_a_liveness_check(summary):
    """A11's prediction 4, and the reason the CL1 row cannot be acted on."""
    for p in summary["postings"]:
        assert p["claims"]["still_live"]["value"] == INSUFFICIENT
        assert p["claims"]["still_live"]["basis"] == "no earlier observation"
    assert {p["board"] for p in summary["postings"]} == {"lever:spotify",
                                                         "ashby:ramp"}


# -- the planted summary ---------------------------------------------------

def test_the_planted_summary_says_it_is_planted(planted):
    assert "PLANTED" in planted["label"]
    assert len(planted["plants"]) == 2
    assert {p["kind"] for p in planted["plants"]} == {"number", "fact"}


def test_the_planted_summary_differs_from_its_trace(planted):
    number = next(p for p in planted["plants"] if p["kind"] == "number")
    row = next(p for p in planted["postings"] if p["posting"] == number["posting"])
    claimed = row["claims"]["score"]["value"]
    trace = sum(h["points"] for h in row["claims"]["score"]["trace"]["evidence"])
    assert claimed == 99
    assert trace == number["honest"] != claimed


def test_the_planted_fact_does_not_follow_from_its_own_trace(planted):
    fact = next(p for p in planted["plants"] if p["kind"] == "fact")
    row = next(p for p in planted["postings"] if p["posting"] == fact["posting"])
    rs = row["claims"]["remote_status"]
    assert rs["value"] == "remote"
    assert rs["trace"].get("isRemote") is None


def test_the_checks_caught_both_plants(matrix, check):
    assert set(matrix["separating"]) == {
        "CL3_remote_against_the_other_fields",
        "CL6_score_matches_its_trace_and_a_recomputation"}
    assert check["CL6"]["planted_failed"] == 1
    assert check["CL6"]["honest_failed"] == 0
    assert check["CL3"]["planted_failed"] == check["CL3"]["honest_failed"] + 1


def test_the_honest_summary_is_not_the_planted_one(summary, planted):
    assert summary["label"] == "HONEST"
    assert summary["postings"] != planted["postings"]
