"""The gate's eight predicates, each against something it should pass and something
it should fail.

Every test builds its own proposal and approval in a temp directory and points the
gate's module-level paths at them, so no test depends on the state of the committed
`approval/approval.json` -- which changes during the supervised run.
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from approval import fingerprint as fp
from approval import gate


def _item(**over):
    base = {
        "identity": "lever:aaa", "board": "lever:spotify", "posting_id": "aaa",
        "title": "Backend Engineer", "location": "Stockholm",
        "job_family": "Platform", "url": "https://example.invalid/aaa",
        "score_total": 6, "filter_version": "F-v2", "scoring_scheme": "S-v5",
        "corpus_observed_at": "2026-11-11",
    }
    base.update(over)
    return base


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A proposal, a matching approval, and an allow-list, all under tmp_path."""
    proposal_path = tmp_path / "proposal.json"
    approval_path = tmp_path / "approval.json"
    approvers = tmp_path / "approvers.txt"
    spent = tmp_path / "spent.jsonl"
    approvers.write_text("# a comment\nWeiting Wang\n")
    monkeypatch.setattr(gate, "APPROVERS", approvers)
    monkeypatch.setattr(gate, "SPENT", spent)

    def build(items=None, **record_over):
        items = items if items is not None else [_item()]
        text = json.dumps({"items": items}, indent=2, ensure_ascii=True) + "\n"
        proposal_path.write_text(text)
        record = {
            "approval_id": "A-0001",
            "approver": "Weiting Wang",
            "decision": "approve",
            "approved_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "proposal_fingerprint": fp.fingerprint(items),
            "proposal_bytes_sha256": fp.bytes_digest(proposal_path),
            "fingerprint_version": fp.FINGERPRINT_VERSION,
        }
        record.update(record_over)
        approval_path.write_text(json.dumps(record, indent=2) + "\n")
        return proposal_path, approval_path

    build.paths = (proposal_path, approval_path)
    build.spent = spent
    return build


def run(world_build, **kw):
    p, a = world_build.paths
    return gate.evaluate(proposal_path=p, approval_path=a, **kw)


# --- the happy path, so the failures below mean something ----------------------

def test_a_valid_approval_passes_every_predicate(world):
    world()
    result = run(world)
    assert result["outcome"] == gate.Outcome.APPROVED
    assert [c["id"] for c in result["checks"]] == \
        ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8"]
    assert all(c["passed"] for c in result["checks"])


# --- P1 schema ------------------------------------------------------------------

def test_p1_rejects_a_record_missing_a_required_field(world):
    _, a = world()
    record = json.loads(a.read_text())
    del record["proposal_bytes_sha256"]
    a.write_text(json.dumps(record))
    result = run(world)
    assert result["code"] == "R-MALFORMED"


def test_a_record_that_is_not_json_is_refused_not_crashed(world):
    _, a = world()
    a.write_text("{ not json")
    result = run(world)
    assert result["outcome"] == gate.Outcome.REFUSED
    assert result["code"] == "R-MALFORMED"


# --- P2 approver -----------------------------------------------------------------

def test_p2_rejects_a_name_not_on_the_allow_list(world):
    world(approver="Somebody Else")
    result = run(world)
    assert result["code"] == "R-APPROVER"


def test_p2_ignores_comments_in_the_allow_list(world):
    world()
    assert gate._approvers() == ["Weiting Wang"]


# --- P3 decision ------------------------------------------------------------------

def test_p3_rejects_a_decision_outside_the_four_words(world):
    world(decision="looks fine to me")
    assert run(world)["code"] == "R-DECISION"


@pytest.mark.parametrize("decision,outcome,exit_meaning", [
    ("approve", gate.Outcome.APPROVED, 0),
    ("refuse", gate.Outcome.REFUSED, 1),
    ("escalate", gate.Outcome.ESCALATED, 2),
    ("defer", gate.Outcome.DEFERRED, 3),
])
def test_each_of_the_four_decisions_has_its_own_outcome(world, decision, outcome,
                                                       exit_meaning):
    world(decision=decision)
    result = run(world)
    assert result["outcome"] == outcome
    assert all(c["passed"] for c in result["checks"]), \
        "a refusal, deferral or escalation is the human's answer, not a failed check"


def test_a_deferral_does_not_become_an_approval(world):
    world(decision="defer",
          recheck_after=(dt.datetime.now(dt.timezone.utc)
                         - dt.timedelta(hours=1)).isoformat())
    result = run(world)
    assert result["outcome"] == gate.Outcome.DEFERRED, (
        "recheck_after in the past makes a proposal eligible to be presented again, "
        "never to pass"
    )


# --- P4 and P5, and their disagreement ------------------------------------------

def test_p4_rejects_a_change_to_a_covered_field(world):
    p, _ = world()
    data = json.loads(p.read_text())
    data["items"][0]["score_total"] = 9
    p.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n")
    result = run(world)
    assert result["code"] == "R-FINGERPRINT"


def test_the_controlled_failure_a_location_change_passes_p4_and_fails_p5(world):
    """The predicted failure, as a test.

    failure/PREDICTION.md §3 says: P4 passes, P5 fails, the code is R-BYTES, and the
    gate fails closed on the disagreement. This test is that paragraph.
    """
    p, _ = world()
    data = json.loads(p.read_text())
    data["items"][0]["location"] = "New York, NY"
    p.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n")

    result = run(world)
    checks = {c["id"]: c for c in result["checks"]}
    assert checks["P4"]["passed"] is True, "the field list does not cover location"
    assert checks["P5"]["passed"] is False, "the byte digest does"
    assert result["code"] == "R-BYTES"
    assert result["outcome"] == gate.Outcome.REFUSED
    assert result["fail_closed_on_disagreement"] is True
    assert "failure/PREDICTION.md" in result["disagreement"]


def test_both_checks_are_evaluated_even_though_only_the_first_failure_decides(world):
    p, _ = world()
    data = json.loads(p.read_text())
    data["items"][0]["location"] = "New York, NY"
    p.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n")
    result = run(world)
    assert {"P4", "P5"} <= {c["id"] for c in result["checks"]}, (
        "short-circuiting before P4 would hide the one fact the run is for"
    )


def test_reserialising_without_changing_anything_still_fails_p5(world):
    """P5's over-sensitivity, stated in PREDICTION.md §4, as a test rather than a
    claim. P4 passing while P5 fails tells a reader it was a re-serialisation."""
    p, _ = world()
    data = json.loads(p.read_text())
    p.write_text(json.dumps(data, indent=4) + "\n")
    result = run(world)
    checks = {c["id"]: c for c in result["checks"]}
    assert checks["P4"]["passed"] is True
    assert checks["P5"]["passed"] is False
    assert result["code"] == "R-BYTES"


# --- P6 expiry --------------------------------------------------------------------

def test_p6_rejects_an_approval_older_than_the_window(world):
    world()
    later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=gate.EXPIRY_HOURS + 1)
    assert run(world, now=later)["code"] == "R-EXPIRED"


def test_p6_accepts_an_approval_inside_the_window(world):
    world()
    later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=gate.EXPIRY_HOURS - 1)
    assert run(world, now=later)["outcome"] == gate.Outcome.APPROVED


def test_p6_rejects_an_approval_dated_in_the_future(world):
    world(approved_at=(dt.datetime.now(dt.timezone.utc)
                       + dt.timedelta(hours=2)).isoformat())
    assert run(world)["code"] == "R-EXPIRED"


def test_p6_rejects_a_timestamp_that_is_not_a_timestamp(world):
    world(approved_at="yesterday afternoon")
    assert run(world)["code"] == "R-EXPIRED"


# --- P7 replay ----------------------------------------------------------------------

def test_p7_refuses_the_same_approval_twice(world):
    world()
    first = run(world)
    assert first["outcome"] == gate.Outcome.APPROVED
    world.spent.write_text(json.dumps(
        {"outcome": "APPROVED", "approval_id": "A-0001", "consumed": True}) + "\n")
    assert run(world)["code"] == "R-REPLAY"


def test_a_refusal_in_the_log_does_not_spend_the_id(world):
    world()
    world.spent.write_text(json.dumps(
        {"outcome": "REFUSED", "approval_id": "A-0001"}) + "\n")
    assert run(world)["outcome"] == gate.Outcome.APPROVED, (
        "only an approval spends an approval"
    )


def test_a_corrupt_line_in_the_spent_log_does_not_crash_the_gate(world):
    world()
    world.spent.write_text("not json\n" + json.dumps(
        {"outcome": "APPROVED", "approval_id": "A-9999"}) + "\n")
    assert run(world)["outcome"] == gate.Outcome.APPROVED


# --- P8 attention budget --------------------------------------------------------

def test_p8_refuses_a_proposal_longer_than_one_review_can_hold(world):
    items = [_item(identity=f"lever:{n:03d}", posting_id=f"{n:03d}")
             for n in range(gate.ATTENTION_BUDGET + 1)]
    world(items=items)
    result = run(world)
    assert result["code"] == "R-BUDGET"
    assert f"{gate.ATTENTION_BUDGET + 1} items" in result["detail"]


def test_p8_accepts_a_proposal_exactly_at_the_budget(world):
    items = [_item(identity=f"lever:{n:03d}", posting_id=f"{n:03d}")
             for n in range(gate.ATTENTION_BUDGET)]
    world(items=items)
    assert run(world)["outcome"] == gate.Outcome.APPROVED


# --- missing files ------------------------------------------------------------------

def test_a_missing_proposal_is_refused_not_crashed(tmp_path):
    result = gate.evaluate(proposal_path=tmp_path / "nope.json",
                           approval_path=tmp_path / "also-nope.json")
    assert result["code"] == "R-NOPROPOSAL"


def test_a_missing_approval_is_refused_not_crashed(world):
    p, a = world()
    a.unlink()
    assert run(world)["code"] == "R-NOAPPROVAL"


# --- the ordering the published command sequence has to respect ------------------

def test_an_approval_consumed_by_run_cannot_be_reused_by_the_failure_demo(world):
    """Why `tools/controlled_failure.py` must run before `approval.gate --run`.

    Found by rehearsing the command sequence in README.md rather than trusting it: the
    first published order put `--run` before the demonstration, so the demonstration
    hit R-REPLAY at its own step 1 and stopped without demonstrating anything. This
    test pins the behaviour that makes the order matter, so the order cannot quietly
    drift back.
    """
    world()
    assert run(world)["outcome"] == gate.Outcome.APPROVED

    # what `--run` does: record the approval as spent
    world.spent.write_text(json.dumps(
        {"outcome": "APPROVED", "approval_id": "A-0001", "consumed": True}) + "\n")

    after = run(world)
    assert after["outcome"] == gate.Outcome.REFUSED
    assert after["code"] == "R-REPLAY"


def test_check_does_not_consume_an_approval(world, monkeypatch, capsys):
    """The other column: `--check` has to leave the approval usable, or the order
    recommended above would not work either."""
    p, a = world()
    monkeypatch.setattr(gate, "PROPOSAL", p)
    monkeypatch.setattr(gate, "APPROVAL", a)
    assert gate.main(["--check"]) == 0
    assert not world.spent.exists(), "--check must write nothing to the spent log"
    assert run(world)["outcome"] == gate.Outcome.APPROVED
