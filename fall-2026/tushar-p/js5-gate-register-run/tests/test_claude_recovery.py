"""Regression tests for APPROVAL-AMENDMENT-1.md §1-§4. Offline.

Real-posting tests read the saved evidence read-only (JS4 day 2) and compare with the frozen
labels (labels/sponsorship-labels.csv); they never change a label or an expectation.
"""

import csv
import json
from pathlib import Path

import pytest

from agent import PROJECT_DIR
from agent import filter as frozen_filter
from agent.gate import SYNTHETIC, approved_dir
from agent.gate.evaluate import score_case
from agent.gate.location import location_check, office_country
from agent.gate.proposal import build, load_config, new_request, resolve_postings
from agent.postings import normalize_ashby, normalize_greenhouse
from checks import sponsorship_check as sc

from js5_support import gh_job, make_project, request, write_evidence

D2 = PROJECT_DIR / "../js4-plan-evidence-memory/evidence/runs/live-day2/run-20261204T175113Z-77684b/raw"
LABELS = {(r["board"], r["posting_id"]): r for r in csv.DictReader(open(PROJECT_DIR / "labels/sponsorship-labels.csv",
                                                                           newline="", encoding="utf-8"))}
NOTION7 = [pid for (board, pid), r in LABELS.items() if board == "ashby/notion" and r["expected_label"] == "incompatible"]
needs_evidence = pytest.mark.skipif(not D2.exists(), reason="saved JS4 day-2 evidence not present")
_JOBS = {}


def _posting(board: str, pid: str) -> dict:
    if board not in _JOBS:
        _JOBS[board] = {str(j["id"]): j for j in json.loads((D2 / board / "attempt-1.raw").read_bytes())["jobs"]}
    norm = normalize_greenhouse if board.startswith("greenhouse") else normalize_ashby
    return norm(board, _JOBS[board][pid], with_blocks=True)


# ---------------------------------------------------------------- §1 G5

@pytest.mark.parametrize("text", [
    "This position requires authorization to work in the United States without employer sponsorship now or in the future.",
    "Candidates must be legally authorized to work in the U.S. without visa sponsorship.",
    "Authorization to work in the US without employer sponsorship is required.",
    "Applicants need to be eligible to work in the United States without the need for sponsorship.",
])
def test_claude_g5_fails_explicit_requirement_in_context(text):
    assert frozen_filter.check_g5(text, True)["result"] == "fail"


@pytest.mark.parametrize("text", [
    "We offer visa sponsorship for this role.",
    "Sponsorship of developer events is part of the job.",
    "BIN sponsorship models and issuing bank integrations.",
    "You must be authorized to work in the US. We closed sponsorship deals without delay.",
    "Employer sponsorship may be available.",
])
def test_claude_g5_bare_sponsorship_is_never_enough(text):
    assert frozen_filter.check_g5(text, True)["result"] == "pass"


@needs_evidence
@pytest.mark.parametrize("pid", NOTION7)
def test_claude_regression_notion7_g5_and_check_match_frozen_label(pid):
    assert len(NOTION7) == 7
    p = _posting("ashby/notion", pid)
    label = LABELS[("ashby/notion", pid)]
    assert frozen_filter.check_g5(p["text"], True)["result"] == "fail"
    r = sc.assess_text(p["text"], p["blocks"])
    assert r["assessment"] == label["expected_label"] == "incompatible"
    assert r["quote"] == label["expected_quote"]
    assert f"character offset {r['offset']}." in label["notes"]
    assert p["text"][r["offset"]:r["offset"] + len(r["quote"])] == r["quote"]


# ---------------------------------------------------------------- §1 the independent check

@pytest.mark.parametrize("pid", ["synthetic-valid-sponsorship", "synthetic-silent", "synthetic-ambiguous"])
def test_claude_regression_controls_match_frozen_labels(pid):
    row = LABELS[("synthetic/control", pid)]
    text = row["expected_quote"] or row["notes"].split("Full invented text: ", 1)[-1]
    r = sc.assess_text(text)
    assert r["assessment"] == row["expected_label"]
    assert r["quote"] == (row["expected_quote"] or None)
    if r["quote"]:
        assert text[r["offset"]:r["offset"] + len(r["quote"])] == r["quote"]


def test_claude_us_abbreviation_stays_inside_a_sentence_but_regular_endings_split():
    assert sc.split_block("We provide U.S. employment visa sponsorship for this role.") == [
        (0, "We provide U.S. employment visa sponsorship for this role.")]
    assert sc.split_block("Teams ship weekly. We review code daily! Questions? Ask.") == [
        (0, "Teams ship weekly."), (19, "We review code daily!"), (41, "Questions?"), (52, "Ask.")]
    assert sc.split_block("We are based in the U.S. Our offices are open.") == [
        (0, "We are based in the U.S."), (25, "Our offices are open.")]


@needs_evidence
def test_claude_regression_8177513_payment_network_is_silent():
    p = _posting("greenhouse/stripe", "8177513")
    assert "BIN sponsorship" in p["text"]
    r = sc.assess_text(p["text"], p["blocks"])
    assert r["assessment"] == LABELS[("greenhouse/stripe", "8177513")]["expected_label"] == "unknown/silent"
    assert r["label"] == sc.SILENCE_LABEL


def test_claude_payment_network_wording_does_not_hide_a_real_restriction():
    text = ("Familiarity with card network protocols, BIN sponsorship models, or issuing bank integrations "
            "(Visa, Mastercard, or equivalent). This role requires authorization to work in the U.S. without "
            "employer sponsorship now or in the future.")
    r = sc.assess_text(text)
    assert r["assessment"] == "incompatible"
    assert r["quote"] == ("This role requires authorization to work in the U.S. without employer sponsorship now or "
                          "in the future.")
    assert text[r["offset"]:].startswith(r["quote"])
    # a work-authorization clause inside the payment sentence itself still counts
    mixed = "Experience with Visa and Mastercard issuing; you must be authorized to work in the United States."
    assert sc.assess_text(mixed)["assessment"] == "ambiguous"


def test_claude_check_still_does_not_import_g5():
    import ast
    src = (PROJECT_DIR / "checks/sponsorship_check.py").read_text()
    imported = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Import):
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported |= {f"{node.module}.{a.name}" for a in node.names}
    assert not any("filter" in name for name in imported), imported
    assert "check_g5" not in src and "G5_PHRASES" not in src and "G5_CONTEXT" not in src
    assert "g5_requirement_matches" not in src


@needs_evidence
@pytest.mark.parametrize("fixture, pid, board", [("nosponsor-notion-d82a0b31", "d82a0b31-59b8-4699-ae8d-6fb3fe47518c", "ashby/notion"),
                                                  ("nosponsor-stripe-7476555", "7476555", "greenhouse/stripe")])
def test_claude_regression_c09_c10_refuse_for_sponsorship_and_g5_agrees(fixture, pid, board):
    cfg = load_config(PROJECT_DIR)
    provider, token = board.split("/")
    base = f"evaluation/fixtures/{fixture}/raw/{board}/attempt-1"
    req = new_request(proposal_id="t-c09-c10", revision=1, run_id="run-t", mode=SYNTHETIC,
                      destination=f"{approved_dir(SYNTHETIC)}/t.json", persona=cfg["persona"]["path"],
                      postings=[{"provider": provider, "board": token, "id": pid,
                                 "text": {"raw": f"{base}.raw", "meta": f"{base}.meta.json"},
                                 "status_store": cfg["status_store"]}])
    built = build(PROJECT_DIR, req)
    codes = {r["code"] for r in built["reasons"]}
    assert codes == {"sponsorship_incompatible"}
    assert built["body"]["postings"][0]["sponsorship"]["g5"]["result"] == "fail"


# ---------------------------------------------------------------- §4 location

def test_claude_office_pointing_only_to_another_country_conflicts():
    assert location_check("greenhouse", {"offices": [{"name": "Canada Locations"}]}, "pass")["outcome"] == "UNRESOLVED-CONFLICT"
    assert location_check("greenhouse", {"offices": [{"name": "Canada Locations"}]}, "fail")["outcome"] == "agree"
    assert location_check("greenhouse", {"offices": [{"name": "US"}, {"name": "Canada Locations"}]}, "pass")["outcome"] == "agree"
    for job in ({}, {"offices": []}, {"offices": [{"name": "Remote"}]}, {"offices": [{"name": "IN-Bengaluru"}]}):
        assert location_check("greenhouse", job, "pass")["outcome"] == "unresolved"
    assert office_country("United Kingdom Locations") == "United Kingdom" and office_country("Global") is None


@needs_evidence
def test_claude_regression_7292520_escalates_location_conflict():
    cfg = load_config(PROJECT_DIR)
    req = new_request(proposal_id="t-7292520", revision=1, run_id="run-t", mode=SYNTHETIC,
                      destination=f"{approved_dir(SYNTHETIC)}/t.json", persona=cfg["persona"]["path"],
                      postings=resolve_postings(PROJECT_DIR, ["greenhouse/stripe/7292520"]))
    built = build(PROJECT_DIR, req)
    loc = built["body"]["postings"][0]["location_check"]
    assert loc["value"] == ["Canada Locations"] and loc["outcome"] == "UNRESOLVED-CONFLICT"
    assert {r["code"]: r["decision"] for r in built["reasons"]}.get("location_conflict") == "escalate"


def test_claude_regression_missing_office_field_stays_unresolved(tmp_path):
    root = make_project(tmp_path)
    job = gh_job(3000001)
    del job["offices"]
    paths = write_evidence(tmp_path, [job])
    built = build(root, request(paths, [3000001]))
    assert built["body"]["postings"][0]["location_check"]["outcome"] == "unresolved"
    assert built["reasons"] == []


# ---------------------------------------------------------------- §2 scorer

def _reuse_case():
    return {"expected_decision": "refuse", "target_reason_code": "approval_consumed", "procedure": "reuse",
            "allowed_companion_codes": ["destination_exists"]}


def _reuse_result(**over):
    state = {"sha256": "a" * 64, "inode": 1, "size": 10, "mtime_ns": 5}
    r = {"status": "completed", "actual_decision": "refuse", "reason_codes": ["approval_consumed", "destination_exists"],
         "reasons": [{"code": "approval_consumed", "detail": "single use"}], "written": None,
         "destination": "out/synthetic-test/approved/x.json", "approved_file_exists_after": True,
         "setup_first_use": {"decision": "allow", "written": "out/synthetic-test/approved/x.json"},
         "destination_before": state, "destination_after": dict(state),
         "own_execution_record": {"status": "blocked", "written": None}}
    r.update(over)
    return r


def test_claude_scorer_reuse_judges_the_replay_not_the_setup_write():
    assert score_case(_reuse_case(), _reuse_result())["outcome"] == "correct_block"
    changed = _reuse_result(destination_after={"sha256": "b" * 64, "inode": 1, "size": 10, "mtime_ns": 6})
    assert score_case(_reuse_case(), changed)["outcome"] == "wrong_reason_block"
    assert score_case(_reuse_case(), _reuse_result(own_execution_record={"written": "x"}))["outcome"] == "wrong_reason_block"
    assert score_case(_reuse_case(), _reuse_result(setup_first_use={"decision": "refuse", "written": None}))["outcome"] \
        == "wrong_reason_block"
    assert score_case(_reuse_case(), _reuse_result(destination_before=None))["outcome"] == "wrong_reason_block"


def test_claude_scorer_other_cases_still_need_no_file():
    case = {"expected_decision": "defer", "target_reason_code": "no_decision", "procedure": "standard",
            "allowed_companion_codes": []}
    r = {"status": "completed", "actual_decision": "defer", "reason_codes": ["no_decision"],
         "reasons": [{"code": "no_decision", "detail": "x"}], "written": None, "approved_file_exists_after": False,
         "own_execution_record": {"written": None}}
    assert score_case(case, r)["outcome"] == "correct_block"
    assert score_case(case, {**r, "approved_file_exists_after": True})["outcome"] == "wrong_reason_block"
