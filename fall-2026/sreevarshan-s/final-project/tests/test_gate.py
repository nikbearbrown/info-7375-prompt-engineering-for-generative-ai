"""Gate outcomes (APPROVAL.md 2.2, 5.1, 6, 14). Written before js5/gate.py existed."""
from collections import Counter
from pathlib import Path

import pytest

from agent import canonical, evidence, gate
from tests.conftest import FRESH_NOW, FRESH_START, syn, syn_snapshot

REPO = Path(__file__).resolve().parents[1]
STALE_NOW = "2026-12-07T12:00:00Z"          # real Nov-30 evidence is stale here
SEEDED_FRESH_NOW = "2026-12-01T12:00:00Z"   # 43 h after the real liveness run (illustration only)


@pytest.fixture(scope="module")
def snap():
    return evidence.load_snapshot(REPO)


def by_key(result):
    return {(r["board"], r["id"]): r for r in result.records}


def run(postings, now=FRESH_NOW, **kw):
    return gate.run(syn_snapshot(postings), now, test_mode=True, **kw)


def one(p, now=FRESH_NOW, others=()):
    res = run([p, *others], now)
    return by_key(res)[(p["board"], p["id"])]


# ---------------------------------------------------------------- real snapshot

def test_real_snapshot_loads_47_with_string_ids(snap):
    assert len(snap.postings) == 47
    assert all(isinstance(p["id"], str) for p in snap.postings)
    assert snap.started_at == "2026-11-30T16:59:42Z"


def test_real_snapshot_with_stale_clock_proposes_nothing(snap):
    res = gate.run(snap, STALE_NOW)
    assert res.proposal is None
    assert res.summary["counts"] == {"propose": 0, "skip": 40, "defer": 6, "escalate": 1}
    deferred = {k for k, r in by_key(res).items() if r["outcome"] == "defer"}
    assert deferred == {("stripe", i) for i in ("8222149", "8346831", "8224915", "8197886", "8243617", "7983456")}
    assert all(by_key(res)[k]["reason"] == "stale_evidence" for k in deferred)
    assert res.summary["skip_rate_percent"] == 85.1


def test_real_snapshot_seeded_fresh_clock(snap):
    res = gate.run(snap, SEEDED_FRESH_NOW, test_mode=True)
    assert res.summary["counts"] == {"propose": 2, "skip": 44, "defer": 0, "escalate": 1}
    k = by_key(res)
    assert k[("stripe", "7983456")]["reason"] == "gone"
    assert k[("stripe", "5601879")]["reason"] == "location_unknown"
    assert k[("stripe", "8243617")]["flags"] == ["clearance_unverified", "gone_twin", "sponsorship_unverified"]
    assert k[("stripe", "8224915")]["flags"] == ["clearance_unverified", "sponsorship_unverified"]
    ids = [q["id"] for q in res.proposal["postings"]]
    assert sorted(ids) == ["8224915", "8243617"]


def test_every_posting_gets_exactly_one_outcome(snap):
    for now in (STALE_NOW, SEEDED_FRESH_NOW):
        res = gate.run(snap, now, test_mode=True)
        assert len(res.records) == 47 and len(by_key(res)) == 47
        assert sum(res.summary["counts"].values()) == 47
        assert all(r["outcome"] in ("propose", "skip", "defer", "escalate") for r in res.records)


def test_removed_posting_is_never_proposed(snap):
    res = gate.run(snap, SEEDED_FRESH_NOW, test_mode=True)
    gone = {(p["board"], p["id"]) for p in snap.postings if p["liveness"]["status"] == "gone"}
    assert len(gone) == 12
    assert not gone & {(q["board"], q["id"]) for q in res.proposal["postings"]}


def test_js4_seniority_defect_does_not_recur(snap):
    res = gate.run(snap, SEEDED_FRESH_NOW, test_mode=True)
    k = by_key(res)
    for pid in ("8716192002", "8784103002"):
        assert "senior_role" in k[("databricks", pid)]["failing"]
        assert k[("databricks", pid)]["outcome"] == "skip"
    for p in snap.postings:
        if gate.is_senior(p["title"]) or gate.is_internship(p["title"]):
            assert k[(p["board"], p["id"])]["outcome"] != "propose"


def test_score_never_changes_an_outcome(snap):
    a = gate.run(snap, SEEDED_FRESH_NOW, test_mode=True)
    for p in snap.postings:
        p = dict(p)
    import copy
    s2 = copy.deepcopy(snap)
    for p in s2.postings:
        p["score"] = 0 if p["score"] else 100
    b = gate.run(s2, SEEDED_FRESH_NOW, test_mode=True)
    assert [(r["id"], r["outcome"], r["reason"]) for r in a.records] == \
           [(r["id"], r["outcome"], r["reason"]) for r in b.records]


# ---------------------------------------------------------------- each check

@pytest.mark.parametrize("labels,title,text,outcome,reason", [
    ({"role_type": "insufficient"}, "Solutions Architect - Data Engineering", "", "skip", "keyword_only_role"),
    ({"role_type": "contradicted"}, "Data Entry Clerk, Machine Learning Team", "", "skip", "keyword_only_role"),
    ({"us_location": "contradicted"}, "Data Engineer", "", "skip", "location_mismatch"),
    ({"us_location": "insufficient"}, "Data Engineer", "", "escalate", "location_unknown"),
    ({"early_career_level": "supported"}, "Senior Data Scientist", "", "escalate", "evidence_conflict"),
    ({"regular_role": "supported"}, "ML Engineer, Intern", "", "escalate", "evidence_conflict"),
    ({"regular_role": "supported"}, "ML Engineer, Co-op", "", "escalate", "evidence_conflict"),
    ({}, "Sr. Machine Learning Engineer", "", "skip", "senior_role"),
    ({"early_career_level": "contradicted"}, "Machine Learning Engineer", "", "skip", "senior_role"),
    ({}, "Machine Learning Engineer, Intern", "", "skip", "internship"),
    ({"regular_role": "contradicted"}, "Machine Learning Engineer", "", "skip", "internship"),
    ({}, "Machine Learning Engineer, Co-op (Fall 2027)", "", "skip", "coop_role"),
    ({"offers_sponsorship": "contradicted"}, "Machine Learning Engineer", "", "skip", "sponsorship_conflict"),
    ({}, "Machine Learning Engineer", "Must be authorized to work in the US without sponsorship.", "skip", "sponsorship_conflict"),
    ({"no_clearance": "contradicted"}, "Machine Learning Engineer", "", "skip", "clearance_required"),
    ({}, "Machine Learning Engineer", "Active Secret clearance required.", "skip", "clearance_required"),
    ({}, "Machine Learning Engineer", "", "propose", None),
    ({"offers_sponsorship": "supported", "no_clearance": "supported"}, "Machine Learning Engineer", "", "propose", None),
])
def test_check_outcomes(labels, title, text, outcome, reason):
    r = one(syn(1, title, text=text, **labels))
    assert (r["outcome"], r["reason"]) == (outcome, reason)


def test_unknown_sponsorship_and_clearance_are_flags_not_confirmations():
    r = one(syn(1))
    assert r["flags"] == ["clearance_unverified", "sponsorship_unverified"]
    # Supported labels clear the flags only where posting text was screened (Lever); a Greenhouse posting
    # without text keeps both flags whatever the labels say (C24, the author's R10 decision).
    r = one(syn(2, board="spotify", text="Plain description.", offers_sponsorship="supported", no_clearance="supported"))
    assert r["flags"] == []
    r = one(syn(3, offers_sponsorship="supported", no_clearance="supported"))
    assert r["flags"] == ["clearance_unverified", "sponsorship_unverified"]


def test_first_reason_and_every_failing_check_are_recorded():
    r = one(syn(1, "Sr. ML Engineer, Intern", us_location="contradicted", role_type="insufficient",
                status="gone"))
    assert r["reason"] == "keyword_only_role"
    assert r["failing"] == ["keyword_only_role", "location_mismatch", "senior_role", "internship", "gone"]


def test_liveness_gone_error_unchecked_and_missing():
    assert one(syn(1, status="gone"))["reason"] == "gone"
    assert (one(syn(2, status="error"))["outcome"], one(syn(2, status="error"))["reason"]) == ("escalate", "liveness_error")
    assert one(syn(3, status="unchecked"))["reason"] == "liveness_error"
    p = syn(4)
    p["liveness"] = None
    assert one(p)["reason"] == "liveness_error"


def test_stale_evidence_defers_even_when_gone_or_live():
    late = "2026-12-04T09:00:01Z"  # 72 h + 1 s after FRESH_START
    assert one(syn(1), late)["reason"] == "stale_evidence"
    assert one(syn(2, status="gone"), late)["reason"] == "stale_evidence"
    assert one(syn(3), "2026-12-04T08:59:59Z")["outcome"] == "propose"  # 1 s left
    at_limit = one(syn(4), "2026-12-04T09:00:00Z")                       # exactly 72 h: fresh (E2 passes)
    assert at_limit["checks"]["E2"] == "pass"
    assert (at_limit["outcome"], at_limit["reason"]) == ("defer", "no_time_to_review")  # 14 C14


def test_content_failures_still_skip_with_stale_evidence():
    assert one(syn(1, us_location="contradicted"), "2026-12-30T00:00:00Z")["reason"] == "location_mismatch"


def test_future_dated_evidence_is_not_fresh():
    assert one(syn(1), "2026-12-01T08:59:59Z")["reason"] == "stale_evidence"


def test_same_title_postings_are_distinguished_by_id():
    live, gone = syn(1, "Machine Learning Engineer, Radar"), syn(2, "Machine Learning Engineer, Radar", status="gone")
    res = run([live, gone])
    k = by_key(res)
    assert k[("stripe", live["id"])]["outcome"] == "propose"
    assert "gone_twin" in k[("stripe", live["id"])]["flags"]
    assert k[("stripe", gone["id"])]["reason"] == "gone"


def test_gone_twin_only_on_same_board():
    live = syn(1, "Data Engineer")
    gone = syn(2, "Data Engineer", board="databricks", status="gone")
    assert "gone_twin" not in one(live, others=[gone])["flags"]


# ---------------------------------------------------------------- budget and proposal

def test_attention_budget_defers_the_eleventh():
    res = run([syn(i, score=100 if i == 11 else 60) for i in range(1, 12)])
    c = res.summary["counts"]
    assert (c["propose"], c["defer"]) == (10, 1)
    deferred = [r for r in res.records if r["outcome"] == "defer"]
    assert deferred[0]["reason"] == "deferred_attention_budget"
    assert deferred[0]["id"] == str(9000010)  # score first (the 100 goes first), then board order, then id
    assert len(res.proposal["postings"]) == 10
    assert sorted(q["queue_position"] for q in res.proposal["postings"]) == list(range(1, 11))


def test_escalations_capped_at_ten():
    res = run([syn(i, us_location="insufficient") for i in range(1, 13)])
    c = Counter(r["reason"] for r in res.records)
    assert c == {"location_unknown": 10, "deferred_escalation_budget": 2}
    assert res.proposal is None


def test_proposal_fields_and_expiry():
    res = run([syn(1), syn(2, status="gone")])
    p = res.proposal
    assert p["approvers"] == ["TEST-FIXTURE-NOT-A-HUMAN"]
    assert p["created_at"] == FRESH_NOW
    assert p["expires_at"] == "2026-12-02T12:00:00Z"          # created + 24 h is earlier
    assert p["fingerprint"] == canonical.fingerprint(p)
    assert [q["id"] for q in p["postings"]] == [syn(1)["id"]]
    assert all(q["action"] == "shortlist_for_manual_review" for q in p["postings"])
    assert p["postings"][0]["recommendation"].startswith("agent recommendation, not an approval")
    late = run([syn(1)], "2026-12-03T20:00:00Z").proposal
    assert late["expires_at"] == "2026-12-04T09:00:00Z"        # evidence limit is earlier


def test_production_proposal_names_the_author_as_only_approver():
    p = gate.run(syn_snapshot([syn(1)]), FRESH_NOW).proposal
    assert p["approvers"] == ["Sreevarshan Sathiyamurthy"]


def test_proposal_spec_binding_is_the_current_approval_md():
    p = run([syn(1)]).proposal
    assert p["spec_sha256"] == canonical.sha256_file(REPO / "APPROVAL.md")
    import re
    header = re.search(r"\*\*Version:\*\* ([0-9.]+)", (REPO / "APPROVAL.md").read_text(encoding="utf-8")).group(1)
    assert p["spec_version"] == header == gate.SPEC_VERSION


def test_nothing_proposed_writes_no_proposal_and_warns():
    res = run([syn(1, status="gone")])
    assert res.proposal is None
    assert res.summary["warnings"] == ["nothing proposed"]


def test_duplicate_posting_identity_is_refused():
    with pytest.raises(gate.GateError, match="duplicate"):
        run([syn(1), syn(1)])
