"""JS4: claim producers, the checks that must fail differently, probe selection, and the planted summary.

The original tests were written from PLAN.md (§7, §11a) before any jsmemory code existed.
The final summary-board regression was added after the run, following PLAN.md §11b.
Real-data cases read saved JS2 and JS4 responses; every other posting is a CONSTRUCTED fixture.
"""
import copy
import json
from pathlib import Path

import pytest

from js4_support import ATS, SNAP, make_base, seeded_ids, seeded_raw
from jsmemory import claims, policy, summary

SUP, CON, UNK = claims.SUPPORTED, claims.CONTRADICTED, claims.UNKNOWN


def idx(board):
    return claims.raw_index(ATS[board], seeded_raw(board))


# ---- raw index: an independent parse ----------------------------------------------------------

def test_raw_index_counts_match_the_snapshot():
    assert {b: len(idx(b)) for b in SNAP} == {"klaviyo": 149, "duolingo": 61, "patchmypc": 5}
    assert set(idx("klaviyo")) == seeded_ids("klaviyo")


# ---- present at fetch ("live") and new/gone -----------------------------------------------------

def test_present_supported_when_id_in_response():
    r = claims.check_present("klaviyo", "7855793003", idx("klaviyo"))
    assert r["verdict"] == SUP and r["check"] == "raw_id_presence"


def test_present_contradicted_when_id_absent():
    r = claims.check_present("klaviyo", "1", idx("klaviyo"))
    assert r["verdict"] == CON


def test_sets_partition():
    s = claims.recompute_sets({"a", "b", "c"}, {"b", "c", "d"})
    assert s == {"new": {"d"}, "gone": {"a"}, "retained": {"b", "c"}}


def test_new_check_uses_raw_bodies_not_memory():
    day1, day2 = {"a", "b"}, {"b", "c"}
    assert claims.check_new({"c"}, day1, day2)["verdict"] == SUP
    bad = claims.check_new({"c", "b"}, day1, day2)        # a lost state write would call b new
    assert bad["verdict"] == CON and bad["detail"]


# ---- location ---------------------------------------------------------------------------------

def test_greenhouse_location_from_raw_field():
    rec = idx("klaviyo")["7855793003"]
    claim = claims.produce_location("klaviyo", "greenhouse", rec)
    assert claim["field_path"] == "location.name"
    assert claims.check_location(claim, idx("klaviyo"))["verdict"] == SUP


def test_lever_remote_is_a_separate_field_from_location():
    pid = "21f4037e-2b38-4f87-8877-fd4096d36e7f"
    claim = claims.produce_location("patchmypc", "lever", idx("patchmypc")[pid])
    assert claim["value"] == {"location": "United States", "workplace_type": "remote"}
    assert claim["field_path"] == "categories.location + workplaceType"
    assert claims.check_location(claim, idx("patchmypc"))["verdict"] == SUP


def test_location_overclaim_is_contradicted():
    claim = claims.produce_location("klaviyo", "greenhouse", idx("klaviyo")["7855793003"])
    planted = copy.deepcopy(claim)
    planted["value"] = {"location": "Remote", "workplace_type": "remote"}
    assert claims.check_location(planted, idx("klaviyo"))["verdict"] == CON


def test_title_check():
    rec = idx("duolingo")[next(iter(idx("duolingo")))]
    claim = claims.produce_title("duolingo", "greenhouse", rec)
    assert claims.check_title(claim, idx("duolingo"))["verdict"] == SUP
    claim["value"] = claim["value"] + " II"
    assert claims.check_title(claim, idx("duolingo"))["verdict"] == CON


# ---- pay --------------------------------------------------------------------------------------

def test_lever_pay_keeps_min_max_currency_interval():
    pid = "31674fe9-9a81-4675-9a1d-073d1188542a"
    claim = claims.produce_pay("patchmypc", "lever", idx("patchmypc")[pid])
    assert claim["value"] == {"min": 100000, "max": 125000, "currency": "USD", "interval": "per-year-salary"}
    assert claims.check_pay(claim, idx("patchmypc"))["verdict"] == SUP


def test_lever_null_range_is_unknown_not_inferred():
    pid = "21f4037e-2b38-4f87-8877-fd4096d36e7f"
    claim = claims.produce_pay("patchmypc", "lever", idx("patchmypc")[pid])
    assert claim["value"] == UNK
    assert claims.check_pay(claim, idx("patchmypc"))["verdict"] == UNK


def test_wrong_pay_number_is_contradicted():
    pid = "31674fe9-9a81-4675-9a1d-073d1188542a"
    claim = claims.produce_pay("patchmypc", "lever", idx("patchmypc")[pid])
    claim["value"] = {**claim["value"], "max": 152000}
    assert claims.check_pay(claim, idx("patchmypc"))["verdict"] == CON


def test_pay_from_a_different_posting_is_contradicted():
    a, b = "31674fe9-9a81-4675-9a1d-073d1188542a", "96e36f66-20a8-4acf-ab54-ea3a23bbf9bf"
    claim = claims.produce_pay("patchmypc", "lever", idx("patchmypc")[b])
    claim["id"] = a
    assert claims.check_pay(claim, idx("patchmypc"))["verdict"] == CON


def test_greenhouse_dollar_text_is_a_candidate_not_a_pay_claim():
    rec = idx("klaviyo")["8041054003"]
    claim = claims.produce_pay("klaviyo", "greenhouse", rec)
    assert claim["value"] == UNK
    assert claims.check_pay(claim, idx("klaviyo"))["verdict"] == UNK


# ---- work authorization and sponsorship ----------------------------------------------------------

def test_lever_not_eligible_for_sponsorship_is_supported_with_the_sentence():
    pid = "21f4037e-2b38-4f87-8877-fd4096d36e7f"
    claim = claims.produce_authorization("patchmypc", "lever", idx("patchmypc")[pid])
    assert claim["value"] == "not_eligible_for_sponsorship"
    assert "NOT eligible for Visa sponsorship" in claim["excerpt"]
    assert claims.check_authorization(claim, idx("patchmypc"))["verdict"] == SUP


def test_flipped_polarity_is_contradicted():
    pid = "21f4037e-2b38-4f87-8877-fd4096d36e7f"
    claim = claims.produce_authorization("patchmypc", "lever", idx("patchmypc")[pid])
    claim["value"] = "will_sponsor"                     # "cannot sponsor" turned into "will sponsor"
    assert claims.check_authorization(claim, idx("patchmypc"))["verdict"] == CON


def test_invented_excerpt_is_contradicted():
    pid = "21f4037e-2b38-4f87-8877-fd4096d36e7f"
    claim = claims.produce_authorization("patchmypc", "lever", idx("patchmypc")[pid])
    claim["excerpt"] = "This position is eligible for Visa sponsorship."
    claim["value"] = "will_sponsor"
    assert claims.check_authorization(claim, idx("patchmypc"))["verdict"] == CON


def test_british_spelling_requirement_is_found():
    claim = claims.produce_authorization("klaviyo", "greenhouse", idx("klaviyo")["8009592003"])
    assert claim["value"] == "requires_existing_authorization"
    assert "work authorisation to work in Australia" in claim["excerpt"]
    assert claims.check_authorization(claim, idx("klaviyo"))["verdict"] == SUP


def test_employer_support_statement_is_not_upgraded_to_visa_sponsorship():
    claim = claims.produce_authorization("klaviyo", "greenhouse", idx("klaviyo")["7777369003"])
    assert claim["value"] == "employer_states_supports_work_authorization"
    assert "supports work authorization" in claim["excerpt"]
    assert claims.check_authorization(claim, idx("klaviyo"))["verdict"] == SUP


@pytest.mark.parametrize("board,pid", [("klaviyo", "8037149003"), ("klaviyo", "8037134003"),
                                       ("duolingo", "8935389002")])
def test_immigration_job_duties_are_unknown_not_a_policy(board, pid):
    claim = claims.produce_authorization(board, ATS[board], idx(board)[pid])
    assert claim["value"] == UNK


@pytest.mark.parametrize("pid", ["7577984003", "7577985003", "7776017003", "7985568003"])
def test_business_sponsor_is_a_negative_probe(pid):
    claim = claims.produce_authorization("klaviyo", "greenhouse", idx("klaviyo")[pid])
    assert claim["value"] == UNK


# ---- probe selection (§11a) ----------------------------------------------------------------

def test_probe_selection_on_the_seeded_snapshot():
    kept = {("klaviyo", "7855793003"), ("klaviyo", "8041054003"),
            ("patchmypc", "21f4037e-2b38-4f87-8877-fd4096d36e7f"),
            ("patchmypc", "a71b827b-c926-4966-9207-dcc4dff7719a")}
    raw = {b: (ATS[b], seeded_raw(b)) for b in SNAP}
    probes = claims.select_probes(raw, kept)
    keys = set(probes)
    assert kept <= keys
    for pid in ("8004625003", "8037149003", "8037134003", "8009592003", "7777369003"):
        assert ("klaviyo", pid) in keys
    assert ("duolingo", "8935389002") in keys
    for pid in ("7577984003", "7577985003", "7776017003", "7985568003"):
        assert "business_sponsor_negative" in probes[("klaviyo", pid)]
    assert ("patchmypc", "31674fe9-9a81-4675-9a1d-073d1188542a") in keys   # first non-null salaryRange
    assert "first_lever_salary_range" in probes[("patchmypc", "31674fe9-9a81-4675-9a1d-073d1188542a")]


# ---- planted summary error (§7, R6) ------------------------------------------------------------

def _seeded_trace(base):
    return {"run_id": "t", "day": "day1-seeded", "boards": [
        {"board": b, "ats": ATS[b], "raw_path": SNAP[b], "outcome": "ok", "postings": n}
        for b, n in (("klaviyo", 149), ("duolingo", 61), ("patchmypc", 5))],
        "diff": None}


def test_valid_summary_passes(tmp_path):
    base = make_base(tmp_path)
    trace = _seeded_trace(base)
    s = summary.build_summary(trace)
    result = summary.check_summary(s, trace, policy.Workspace(base))
    assert result["ok"], result


def test_planted_99_is_refused_and_names_both_numbers(tmp_path):
    base = make_base(tmp_path)
    trace = _seeded_trace(base)
    s = summary.plant(summary.build_summary(trace), board="klaviyo", field="postings", value=99)
    assert s["planted"] is True and "99" in s["text"]
    result = summary.check_summary(s, trace, policy.Workspace(base))
    assert not result["ok"]
    assert {"board": "klaviyo", "field": "postings", "summary": 99, "recomputed": 149} in result["mismatches"]


def test_check_recomputes_from_raw_not_from_the_trace_count(tmp_path):
    # If the trace's own count were wrong, the summary built from it must still be caught.
    base = make_base(tmp_path)
    trace = _seeded_trace(base)
    trace["boards"][1]["postings"] = 60
    result = summary.check_summary(summary.build_summary(trace), trace, policy.Workspace(base))
    assert not result["ok"]
    assert {"board": "duolingo", "field": "postings", "summary": 60, "recomputed": 61} in result["mismatches"]


def test_text_that_disagrees_with_fields_is_refused(tmp_path):
    base = make_base(tmp_path)
    trace = _seeded_trace(base)
    s = summary.build_summary(trace)
    s["text"] = s["text"].replace("149", "99")
    assert not summary.check_summary(s, trace, policy.Workspace(base))["ok"]


def test_post_run_summary_rejects_omitted_trace_board():
    """§11b: a valid saved summary passes; omitting one traced board must not pass."""
    base = Path(__file__).resolve().parents[1]
    run_id = "2026-11-29T04-07-22Z_day2-live"
    trace = json.loads((base / "runs/js4" / f"{run_id}_trace.json").read_text())
    valid = json.loads((base / "runs/js4" / f"{run_id}_summary.json").read_text())
    ws = policy.Workspace(base)
    assert summary.check_summary(valid, trace, ws)["ok"]

    omitted = copy.deepcopy(valid)
    del omitted["boards"]["patchmypc"]
    omitted["text"] = summary.render(omitted["boards"])
    result = summary.check_summary(omitted, trace, ws)
    assert not result["ok"]
    assert {"board": "patchmypc", "field": "board", "summary": "absent",
            "recomputed": "present"} in result["mismatches"]
