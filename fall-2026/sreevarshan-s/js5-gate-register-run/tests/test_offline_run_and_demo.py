"""offline_run and demo, in temporary folders. Written alongside the modules."""
import json

from js5 import demo, offline_run
from tests.conftest import REPO, seeded_root, tree_state


def test_offline_run_on_stale_bundle_defers_and_proposes_nothing(tmp_path):
    root = seeded_root(tmp_path)
    before = tree_state(root / "inputs")
    d = offline_run.run(root=root, runs_dir=tmp_path / "runs", approvals_dir=tmp_path / "approvals",
                        output_dir=tmp_path / "out", clock=lambda: "2026-12-07T21:00:00Z")
    s = json.loads((d / "summary.json").read_text())
    assert s["evaluated_count"] == 47 and s["counts"]["propose"] == 0 and s["evidence_fresh"] is False
    assert not (d / "proposal.json").exists()
    trace = json.loads((d / "trace.json").read_text())
    assert trace["audit_line"]["effective_outcome"] == "defer" and trace["audit_line"]["reason"] == "no proposal file"
    assert trace["audit_line"]["mode"] == "production" and trace["network_requests"] == 0
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["audit.jsonl"]
    assert not (tmp_path / "approvals").exists()
    assert "Responsible deferral" in (d / "REPORT.md").read_text()
    assert tree_state(root / "inputs") == before


def test_offline_run_with_fresh_clock_writes_production_proposal_but_defers_without_record(tmp_path):
    root = seeded_root(tmp_path)
    d = offline_run.run(root=root, runs_dir=tmp_path / "runs", approvals_dir=tmp_path / "approvals",
                        output_dir=tmp_path / "out", clock=lambda: "2026-12-01T12:00:00Z")
    p = json.loads((d / "proposal.json").read_text())
    assert p["approvers"] == ["Sreevarshan Sathiyamurthy"] and len(p["postings"]) == 2
    trace = json.loads((d / "trace.json").read_text())
    assert trace["audit_line"]["effective_outcome"] == "defer" and trace["audit_line"]["reason"] == "no approval record"


def test_offline_run_has_no_clock_option():
    src = (REPO / "js5" / "offline_run.py").read_text()
    assert "--now" not in src[src.index("def main"):]


def test_demos_are_labelled_and_behave_as_documented(tmp_path):
    traces = {t["name"]: t for t in demo.run(base=tmp_path / "demo", stale_now="2026-12-07T21:00:00Z")}
    v = traces["seeded_valid_test_approval"]["steps"]
    assert [s["effective"] for s in v] == ["approve", "refused_by_gate"] and v[1]["failed_rules"] == [14]
    assert traces["seeded_no_record"]["steps"][0]["effective"] == "defer"
    st = traces["stale_test_approval_refused"]["steps"][0]
    assert st["effective"] == "refused_by_gate" and {3, 13} <= set(st["failed_rules"])
    for name in traces:
        d = tmp_path / "demo" / name
        assert "TEST" in (d / "README.md").read_text()
        for rec in (d / "approvals").glob("*.json"):
            r = json.loads(rec.read_text())
            assert r["fixture"] is True and r["reviewer"] == "TEST-FIXTURE-NOT-A-HUMAN"
    sl = json.loads((tmp_path / "demo/seeded_valid_test_approval/approved_shortlist.json").read_text())
    assert sl["_comment"].startswith("TEST") and len(sl["entries"]) == 2


def test_fabricated_production_record_demo_is_refused_and_keeps_no_record(tmp_path):
    t = demo.fabricated_record_demo(base=tmp_path / "demo")
    d = tmp_path / "demo/fabricated_production_record_refused"
    assert t["mode"] == "production" and t["effective"] == "refused_by_gate" and t["failed_rules"] == [16]
    assert t["other_rules_passed"] and t["written"] == [] and not t["shortlist_exists"]
    assert sorted(p.name for p in d.iterdir()) == ["README.md", "audit.jsonl", "proposal.json", "trace.json"]
    assert "not human authentication" in (d / "README.md").read_text()
