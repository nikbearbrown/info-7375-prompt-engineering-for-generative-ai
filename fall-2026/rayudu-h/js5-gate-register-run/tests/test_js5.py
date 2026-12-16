"""JS5 gate tests (APPROVAL.md): fingerprint, predicate P1-P7, release-time refusal, item checks. No network."""
import copy
import datetime as dt
import json

import pytest

from jsagent import net
from js5 import gate

T0 = dt.datetime(2026, 12, 16, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=-5)))


def proposal(n=2):
    items = [{"key": f"greenhouse:anthropic:{i}", "title": f"ML Engineer {i}", "location": "Boston, MA",
              "url": f"https://x/{i}", "text_sha256": gate.sha(f"text {i}")} for i in range(n)]
    binding = {"scope": {"run_id": "run-1", "boards": list(gate.BOARDS)}, "created_at": T0.isoformat(),
               "expires_at": (T0 + dt.timedelta(hours=24)).isoformat(), "items": items}
    return {"proposal_id": "p1", "binding": binding, "items_detail": items}


def approval(prop, **over):
    fp = gate.fingerprint(prop["binding"])
    rec = {"at": (T0 + dt.timedelta(hours=1)).isoformat(), "approver": "Hemanth Rayudu", "decision": "approve",
           "fp8": fp[:8], "fingerprint_shown": fp, "proposal": "proposals/p1.json", "quote": "approve " + fp[:8]}
    rec.update(over)
    return rec


NOW = T0 + dt.timedelta(hours=2)


def test_one_character_changes_the_fingerprint_and_the_old_yes_stops_counting():
    p = proposal()
    rec = approval(p)
    assert gate.predicate(p, [rec], "run-1", NOW)["verdict"] == "approved"
    q = copy.deepcopy(p)
    q["binding"]["items"][1]["text_sha256"] = gate.sha("text 1.")          # one character
    r = gate.predicate(q, [rec], "run-1", NOW)
    assert r["verdict"] == "refused" and "P3" in r["reason"] and "approval is for" in r["reason"]


def test_no_approval_is_not_yet():
    assert gate.predicate(proposal(), [], "run-1", NOW)["verdict"] == "deferred"


@pytest.mark.parametrize("over,failed", [
    ({"approver": "Claude Code"}, "P1"),
    ({"approver": "Priya Nair"}, "P1"),
    ({"fp8": "00000000"}, "P4"),
])
def test_wrong_approver_or_prefix_is_refused(over, failed):
    p = proposal()
    r = gate.predicate(p, [approval(p, **over)], "run-1", NOW)
    assert r["verdict"] == "refused" and failed in r["reason"]


def test_expired_and_other_scope_are_refused():
    p = proposal()
    assert "P5" in gate.predicate(p, [approval(p)], "run-1", T0 + dt.timedelta(hours=25))["reason"]
    assert "P6" in gate.predicate(p, [approval(p)], "run-2", NOW)["reason"]


def test_refuse_and_defer_are_honoured():
    p = proposal()
    assert gate.predicate(p, [approval(p, decision="refuse")], "run-1", NOW)["verdict"] == "refused"
    assert gate.predicate(p, [approval(p, decision="defer")], "run-1", NOW)["verdict"] == "deferred"
    later = approval(p, decision="refuse", at=(T0 + dt.timedelta(hours=1, minutes=5)).isoformat())
    assert gate.predicate(p, [approval(p), later], "run-1", NOW)["verdict"] == "refused"


def test_one_dead_item_refuses_the_whole_release_and_writes_nothing(tmp_path, monkeypatch):
    p = proposal(3)
    pf = tmp_path / "p1.json"
    pf.write_text(json.dumps(p))
    ap = tmp_path / "approvals.jsonl"
    ap.write_text(json.dumps(approval(p)) + "\n")
    monkeypatch.setattr(gate, "ROOT", tmp_path)

    def fetch(policy, url, timeout):
        if url.endswith("/1"):
            raise net.Permanent("HTTP 404")
        return b"{}"
    rel = gate.release(pf, ap, "run-1", now=NOW, fetch=fetch, out_dir=tmp_path / "approved")
    assert rel["verdict"] == "refused" and "greenhouse:anthropic:1" in rel["reason"]
    assert not (tmp_path / "approved").exists()
    rel = gate.release(pf, ap, "run-1", now=NOW, fetch=lambda *a: b"{}", out_dir=tmp_path / "approved")
    assert rel["verdict"] == "released" and (tmp_path / "approved" / "p1.json").exists()


@pytest.mark.parametrize("loc,want", [
    ("San Francisco", "pass"), ("San Francisco, CA | New York City, NY", "pass"), ("Remote (United States)", "pass"),
    ("London, UK; Ontario, CAN; Remote-Friendly, United States", "pass"),
    ("Ontario, CAN", "skip"), ("Dublin, IE", "skip"), ("Zürich, CH", "skip"), ("Belgrade", "skip"),
    ("Remote-Friendly (Travel-Required)", "defer"), ("Remote", "defer"),
])
def test_location(loc, want):
    assert gate.location_check(loc)[0] == want


def test_authorization_and_escalation():
    anth = "We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every candidate."
    assert gate.authorization_check(anth)[0] == "pass"
    assert gate.authorization_check("We are unable to sponsor visas for this position.")[0] == "skip"
    assert gate.authorization_check("Applicants must be U.S. citizens.")[0] == "skip"
    assert gate.authorization_check("Active TS/SCI clearance.")[0] == "skip"
    e = gate.escalation_check("you need to have or independently obtain full-time work authorization in the US")
    assert e[0] == "escalate" and "DSO" in e[1]
    assert gate.escalation_check("Python and SQL.")[0] == "pass"


def test_narrow_is_a_new_proposal_that_needs_its_own_yes():
    p = proposal(3)
    p["items_detail"] = [dict(it, rank=i + 1) for i, it in enumerate(p["items_detail"])]
    rec = approval(p)
    n = gate.narrow(p, [2], now=T0 + dt.timedelta(minutes=30))
    assert len(n["binding"]["items"]) == 2 and n["binding"]["expires_at"] == p["binding"]["expires_at"]
    n["proposal_id"] = "p1"                                   # even under the same name, the old yes doesn't ride
    assert gate.predicate(n, [rec], "run-1", NOW)["verdict"] == "refused"


def test_filter_cannot_tell_is_deferred_not_skipped():
    from js3 import filterdoc
    entry = {"title": "ML Engineer", "location": "Boston, MA", "status": "listed", "status_source": "run-1"}
    a = gate.assess(entry, "Python, SQL.", filterdoc.load(), "run-1")       # under 200 characters: R13
    assert a["outcome"] == "defer" and a["decided_by"] == "G0"


def test_review_F8_listed_without_text_in_this_run_is_deferred():
    from js3 import filterdoc
    entry = {"title": "ML Engineer", "location": "Boston, MA", "status": "listed",
             "status_source": "S5 job endpoint HTTP 200, run-1", "decision": {"value": "kept", "rule": "R10", "score": 6}}
    a = gate.assess(entry, None, filterdoc.load(), "run-1")
    assert a["outcome"] == "defer" and a["decided_by"] == "G1"


def test_review_F3_latest_by_time_not_file_order():
    p = proposal()
    early_refuse = approval(p, decision="refuse", at=(T0 + dt.timedelta(minutes=30)).isoformat())
    later_ok = approval(p)                                      # 1 hour after T0
    assert gate.predicate(p, [later_ok, early_refuse], "run-1", NOW)["verdict"] == "approved"


def test_review_F7_more_authorization_wording():
    assert gate.authorization_check("Candidates must be authorized to work in the United States without sponsorship.")[0] == "skip"
    assert gate.authorization_check("Due to ITAR, applicants must be U.S. persons.")[0] == "skip"
