"""Approval validation, rules 0-15 (APPROVAL.md 2.3, 5.2, 14). Written before js5/approval.py existed.

Every record here is a synthetic TEST fixture (fixture: true, reviewer TEST-FIXTURE-NOT-A-HUMAN),
except where a test builds a production-shaped record in memory to show it is refused.
"""
import copy
import json

import pytest

from js5 import approval as a
from js5 import canonical
from tests.conftest import SEEDED_APPROVE, SEEDED_BUILD, SEEDED_RUN, seeded_proposal, seeded_root


@pytest.fixture
def env(tmp_path):
    root = seeded_root(tmp_path)
    p = seeded_proposal(root)
    return root, p


def check(root, p, rec, now=SEEDED_RUN, test_mode=True, **kw):
    return a.validate(p, rec, now=now, root=root, spec_path=root / "APPROVAL.md", test_mode=test_mode, **kw)


def rec_for(p, **kw):
    return a.make_test_record(p, approved_at=SEEDED_APPROVE, **kw)


def test_seeded_proposal_has_two_postings(env):
    _, p = env
    assert sorted(q["id"] for q in p["postings"]) == ["8224915", "8243617"]
    assert p["approvers"] == ["TEST-FIXTURE-NOT-A-HUMAN"]


def test_valid_test_approval_authorizes(env):
    root, p = env
    v = check(root, p, rec_for(p))
    assert v["failed"] == [] and v["effective"] == "approve" and v["authorized"] is True


def test_no_record_means_defer_never_approve(env):
    root, p = env
    v = check(root, p, None)
    assert (v["effective"], v["authorized"]) == ("defer", False)


@pytest.mark.parametrize("decision", ["refuse", "defer", "escalate"])
def test_other_valid_decisions_do_not_authorize(env, decision):
    root, p = env
    v = check(root, p, rec_for(p, decision=decision, question="Is Seattle in scope?" if decision == "escalate" else None))
    assert v["failed"] == [] and v["effective"] == decision and v["authorized"] is False


def failed(root, p, rec, **kw):
    return check(root, p, rec, **kw)["failed"]


# rule 0
@pytest.mark.parametrize("mutate", [
    lambda r: r.pop("fingerprint"),
    lambda r: r.update(fixture="true"),
    lambda r: r.update(acknowledged_flags=[]),
    lambda r: r.update(extra="x"),
    lambda r: r.update(approved_at="2026-12-01 12:30"),
])
def test_rule0_malformed_record(env, mutate):
    root, p = env
    r = rec_for(p)
    mutate(r)
    v = check(root, p, r)
    assert v["failed"] == [0] and v["effective"] == "refused_by_gate"


def test_rule0_record_not_an_object(env):
    root, p = env
    assert failed(root, p, ["approve"]) == [0]


def test_rule0_malformed_proposal(env):
    root, p = env
    r = rec_for(p)
    p = copy.deepcopy(p)
    p["postings"][0]["id"] = 8224915
    assert 0 in failed(root, p, r)


# rule 1 and the changed-proposal case
def test_rule1_changed_posting_id_same_title(env):
    root, p = env
    r = rec_for(p)
    changed = copy.deepcopy(p)
    q = next(q for q in changed["postings"] if q["id"] == "8243617")
    q["id"] = "7983456"                     # same title "Machine Learning Engineer, Radar", gone
    v = check(root, changed, r)
    assert 1 in v["failed"] and v["effective"] == "refused_by_gate"
    assert v["recomputed_fingerprint"] != r["fingerprint"]


def test_rule1_record_for_another_fingerprint(env):
    root, p = env
    r = rec_for(p)
    r["fingerprint"] = "f" * 64
    assert 1 in failed(root, p, r)


# rule 2
def test_rule2_source_hash_changed(env):
    root, p = env
    r = rec_for(p)
    f = root / "inputs/js4/liveness_results.json"
    f.write_bytes(f.read_bytes() + b" ")
    assert 2 in failed(root, p, r)


def test_rule2_spec_changed(env):
    root, p = env
    r = rec_for(p)
    (root / "APPROVAL.md").write_text("edited", encoding="utf-8")
    assert 2 in failed(root, p, r)


def test_rule2_source_file_missing(env):
    root, p = env
    r = rec_for(p)
    (root / "inputs/js3/claim_labels.json").unlink()
    v = check(root, p, r)
    assert 2 in v["failed"] and not v["authorized"]


# rule 3
def test_rule3_approval_expires(env):
    root, p = env
    assert 3 in failed(root, p, rec_for(p), now=p["expires_at"])
    late = rec_for(p)
    late["approved_at"] = p["expires_at"]
    assert 3 in failed(root, p, late)
    early = rec_for(p)
    early["approved_at"] = "2026-12-01T11:59:59Z"
    assert 3 in failed(root, p, early)


# rule 4
@pytest.mark.parametrize("reviewer", ["claude", "agent", "Sreevarshan Sathiyamurthy", "", "someone"])
def test_rule4_unauthorized_reviewer_in_test_mode(env, reviewer):
    root, p = env
    r = rec_for(p)
    r["reviewer"] = reviewer
    assert 4 in failed(root, p, r)


# rules 4/5/6: a test record and a test proposal are never valid in production
def test_fake_approval_fixture_rejected_in_production(env):
    root, p = env
    v = check(root, p, rec_for(p), test_mode=False)
    assert {4, 5, 6} <= set(v["failed"]) and not v["authorized"]


def test_production_shaped_record_without_tty_marker_refused(env):
    root, p = env
    prod = copy.deepcopy(p)
    prod["approvers"] = ["Sreevarshan Sathiyamurthy"]
    prod["fingerprint"] = canonical.fingerprint(prod)
    r = rec_for(prod)
    r.update(reviewer="Sreevarshan Sathiyamurthy", fixture=False, recorded_by="a script")
    v = check(root, prod, r, test_mode=False)
    # rule 5 (wrong recorder) and rule 16 (production authenticity never established, C22)
    assert v["failed"] == [5, 16] and not v["authorized"]   # in memory only; never written to approvals/


def test_rule6_production_record_in_test_mode(env):
    root, p = env
    r = rec_for(p)
    r["fixture"] = False
    assert 6 in failed(root, p, r)


# rule 7
def test_rule7_more_than_ten_postings(env):
    root, p = env
    big = copy.deepcopy(p)
    base = big["postings"][0]
    big["postings"] = [dict(base, id=str(9100000 + i), queue_position=i + 1) for i in range(11)]
    big["fingerprint"] = canonical.fingerprint(big)
    assert 7 in failed(root, big, rec_for(big))


# rule 8
def test_rule8_recheck_fails_when_posting_no_longer_proposable(env):
    root, p = env
    f = root / "inputs/js4/liveness_results.json"
    lv = json.loads(f.read_text(encoding="utf-8"))
    for x in lv["results"]:
        if x["id"] == "8224915":
            x["status"] = "gone"
    f.write_text(json.dumps(lv), encoding="utf-8")
    v = check(root, p, rec_for(p))
    assert 8 in v["failed"] and 2 in v["failed"]


# rule 9
def test_rule9_missing_warning_acknowledgement(env):
    root, p = env
    r = rec_for(p)
    r["acknowledged_flags"]["stripe:8243617"].remove("gone_twin")
    assert failed(root, p, r) == [9]


def test_rule9_acknowledging_an_unshown_flag(env):
    root, p = env
    r = rec_for(p)
    r["acknowledged_flags"]["stripe:8224915"].append("gone_twin")
    assert failed(root, p, r) == [9]


# rule 10
def test_rule10_conflicting_record_for_same_fingerprint(env):
    root, p = env
    assert 10 in failed(root, p, rec_for(p), sibling_records=[rec_for(p, decision="refuse")])
    assert 10 not in failed(root, p, rec_for(p), sibling_records=[rec_for(p)])


# rule 11
def test_rule11_unknown_decision(env):
    root, p = env
    r = rec_for(p)
    r["decision"] = "approve_all"
    assert 11 in failed(root, p, r)
    e = rec_for(p, decision="escalate")
    assert 11 in failed(root, p, e)       # escalate needs a question


# rule 12
@pytest.mark.parametrize("mutate", [
    lambda r: r.update(expires_at="2026-12-02T13:00:00Z"),
    lambda r: r["source_snapshot"].update(liveness_started_at="2026-11-30T16:59:43Z"),
    lambda r: r["postings"].pop(),
    lambda r: r["postings"].append(["stripe", "7983456"]),
])
def test_rule12_wrong_scope_copied_into_record(env, mutate):
    root, p = env
    r = rec_for(p)
    mutate(r)
    assert 12 in failed(root, p, r)


# rule 13
def test_rule13_evidence_expires_before_proposal_check(env):
    root, p = env
    v = check(root, p, rec_for(p), now="2026-12-03T17:00:00Z")   # > 72 h after 2026-11-30T16:59:42Z
    assert 13 in v["failed"] and 3 in v["failed"]


# rule 14
def test_rule14_replay_of_executed_approval(env):
    root, p = env
    audit = [{"event": "executed", "recomputed_fingerprint": p["fingerprint"]}]
    assert failed(root, p, rec_for(p), audit_lines=audit) == [14]


# rule 15
def test_rule15_action_surface(env):
    root, p = env
    wide = copy.deepcopy(p)
    wide["postings"][0]["action"] = "apply"
    v = check(root, wide, rec_for(p))
    assert 15 in v["failed"] and not v["authorized"]


def test_validate_does_not_mutate(env):
    root, p = env
    r = rec_for(p)
    before = json.dumps([p, r], sort_keys=True)
    check(root, p, r)
    assert json.dumps([p, r], sort_keys=True) == before


def test_make_test_record_is_always_labelled_fixture(env):
    _, p = env
    r = rec_for(p)
    assert r["fixture"] is True and r["reviewer"] == "TEST-FIXTURE-NOT-A-HUMAN"
    assert r["recorded_by"] == a.TEST_RECORDER
