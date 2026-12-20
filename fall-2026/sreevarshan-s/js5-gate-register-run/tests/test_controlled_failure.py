"""N19 regression test, added after the controlled-failure outcome was recorded (CONTROLLED_FAILURE.md Part 2)."""
import json

from js5 import check_fingerprint as cf
from js5 import controlled_failure as c

ORIG = "96f2e6833b3a5cb3a7733602f170a7d4c227f4441dcb3bd42374fa64398f5dc6"
CHANGED = "859aa7ea595aa8ab9520f9b55015fd2769917687a2d2c9801d18e50e566a8521"


def test_controlled_failure_replay(tmp_path):
    t = c.trigger(tmp_path / "cf")
    s = {x["step"]: x for x in t["steps"]}
    # Fingerprints depend on APPROVAL.md's sha256; if the spec changes they change, so compare
    # them to the independent checker, and to the recorded values only when the spec is unchanged.
    orig = json.loads((tmp_path / "cf/original/proposal.json").read_text())
    changed = json.loads((tmp_path / "cf/changed/proposal.json").read_text())
    assert cf.fingerprint(orig) == orig["fingerprint"] == changed["fingerprint"] != cf.fingerprint(changed)
    if t["spec_sha256"] == "ac583ea74b6d19d7e5fcfa3d084dce057d8981a5c05c3c9b425e2651258a3f68":
        assert (orig["fingerprint"], cf.fingerprint(changed)) == (ORIG, CHANGED)
    assert s[2]["effective"] == "approve" and s[2]["failed"] == []
    assert s[5]["effective"] == "refused_by_gate" and s[5]["failed_rules"] == [1, 8, 9, 12]
    assert s[5]["written"] == [] and s[5]["event"] == "not_executed"
    assert s[5]["run_dir_before"] == {} and list(s[5]["run_dir_after"]) == ["audit.jsonl"]
    assert s[5]["recomputed_fingerprint"] == cf.fingerprint(changed)
    assert (s[7]["original"]["exit"], s[7]["changed"]["exit"]) == (0, 1)
    runs = s[8]["runs"]
    assert [r["effective"] for r in runs] == ["defer", "defer", "approve"] and s[8]["shortlist_entries"] == 2
    assert s[8]["new_fingerprint"] not in (orig["fingerprint"], cf.fingerprint(changed))
    assert t["outside_unchanged"] is True


def test_recorded_trace_matches_the_outcome_section():
    t = json.loads((c.OUT / "trace.json").read_text())
    s = {x["step"]: x for x in t["steps"]}
    assert s[5]["failed_rules"] == [1, 8, 9, 12] and s[5]["recomputed_fingerprint"] == CHANGED
    assert s[1]["fingerprint"] == ORIG and t["outside_unchanged"] is True
    assert "not a human approval" in t["kind"]
