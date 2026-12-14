"""Regression tests for the critical-review findings (packet/audit-note.md R2-R8, R14).

Written after the findings were recorded (commit 07b3558) and before the fixes.
"""
import copy
import json
import shutil

import pytest

from js5 import approval as a
from js5 import canonical, check_fingerprint as cf, evidence, gate
from js5 import supervised_run as sr
from tests.conftest import SEEDED_APPROVE, SEEDED_RUN, seeded_proposal, seeded_root


@pytest.fixture
def env(tmp_path):
    root = seeded_root(tmp_path)
    p = seeded_proposal(root)
    prop = tmp_path / "proposal.json"
    prop.write_text(json.dumps(p), encoding="utf-8")
    appr, out = tmp_path / "approvals", tmp_path / "out"
    appr.mkdir()
    return root, p, prop, appr, out


def go(root, prop, appr, out, now=SEEDED_RUN, **kw):
    return sr.run(prop, root=root, approvals_dir=appr, output_dir=out, now=now, test_mode=True,
                  spec_path=root / "APPROVAL.md", label="pytest", **kw)


def put(appr, rec, name=None):
    (appr / f"{name or rec['fingerprint']}.json").write_text(json.dumps(rec), encoding="utf-8")


# R3: the recheck uses the liveness file the proposal names
def test_rule8_rechecks_against_the_proposals_liveness_file(tmp_path):
    root = seeded_root(tmp_path)
    lv = json.loads((root / "inputs/js4/liveness_results.json").read_text())
    lv["run"]["started_at"] = "2026-12-07T10:00:00+00:00"
    for x in lv["results"]:
        x["checked_at"] = "2026-12-07T10:00:00+00:00"
    rel = "output/refresh/X/liveness_results.json"
    (root / rel).parent.mkdir(parents=True)
    (root / rel).write_text(json.dumps(lv))
    p = gate.run(evidence.load_snapshot(root, rel), "2026-12-07T12:00:00Z", test_mode=True,
                 spec_path=root / "APPROVAL.md").proposal
    assert p and rel in p["source_snapshot"]["files"]
    rec = a.make_test_record(p, approved_at="2026-12-07T12:30:00Z")
    v = a.validate(p, rec, now="2026-12-07T13:00:00Z", root=root, spec_path=root / "APPROVAL.md", test_mode=True)
    assert v["effective"] == "approve", v["rules"]["8"]


def test_rule8_fails_when_the_proposal_names_no_single_liveness_file(env):
    root, p, *_ = env
    q = copy.deepcopy(p)
    q["source_snapshot"]["files"]["output/refresh/Y/liveness_results.json"] = "0" * 64
    v = a.validate(q, a.make_test_record(q, approved_at=SEEDED_APPROVE), now=SEEDED_RUN, root=root,
                   spec_path=root / "APPROVAL.md", test_mode=True)
    assert 8 in v["failed"]


# R4: a crash between the shortlist write and the audit line cannot lead to a replay
def test_crash_after_shortlist_write_does_not_allow_replay(env, monkeypatch):
    root, p, prop, appr, out = env
    put(appr, a.make_test_record(p, approved_at=SEEDED_APPROVE))
    real = sr._write_shortlist

    def crash(*args, **kw):
        real(*args, **kw)
        raise SystemExit("simulated crash")
    monkeypatch.setattr(sr, "_write_shortlist", crash)
    with pytest.raises(SystemExit):
        go(root, prop, appr, out)
    monkeypatch.setattr(sr, "_write_shortlist", real)
    events = [json.loads(x)["event"] for x in (out / "audit.jsonl").read_text().splitlines()]
    assert events == ["executing"]
    res = go(root, prop, appr, out)
    assert res["effective"] == "refused_by_gate" and 14 in res["audit_line"]["failed_rules"]
    assert len(json.loads((out / "approved_shortlist.json").read_text())["entries"]) == 2


def test_shortlist_entries_count_as_executed_even_if_audit_is_lost(env):
    root, p, prop, appr, out = env
    put(appr, a.make_test_record(p, approved_at=SEEDED_APPROVE))
    assert go(root, prop, appr, out)["effective"] == "approve"
    (out / "audit.jsonl").unlink()
    res = go(root, prop, appr, out)
    assert res["effective"] == "refused_by_gate" and 14 in res["audit_line"]["failed_rules"]


# R5: a torn audit line is reported, not fatal
def test_torn_audit_line_is_tolerated_and_reported(env):
    root, p, prop, appr, out = env
    out.mkdir()
    (out / "audit.jsonl").write_text('{"partial": ', encoding="utf-8")
    res = go(root, prop, appr, out)
    assert res["effective"] == "defer" and res["audit_line"]["torn_audit_lines"] == 1


# R6: PAUSE in the repository root always applies; production refuses --root
def test_pause_in_repository_root_applies_whatever_root(env, monkeypatch, tmp_path):
    root, p, prop, appr, out = env
    fake_repo = tmp_path / "repo"
    fake_repo.mkdir()
    (fake_repo / "PAUSE").write_text("")
    monkeypatch.setattr(sr, "REPO", fake_repo)
    put(appr, a.make_test_record(p, approved_at=SEEDED_APPROVE))
    res = go(root, prop, appr, out)
    assert res["effective"] == "defer" and "PAUSE" in res["reason"]


def test_production_cli_refuses_root():
    assert sr.main(["--proposal", "x.json", "--root", "/tmp"]) == 2


# R14: production folders never take an injected clock
def test_injected_clock_refused_for_production_folders(env):
    root, p, prop, *_ = env
    with pytest.raises(ValueError, match="clock"):
        sr.run(prop, now=SEEDED_RUN, test_mode=False)


# R8: stored fingerprint must be a 64-hex value equal to the recomputed one
def test_stored_fingerprint_must_equal_recomputed(env):
    root, p, prop, appr, out = env
    q = copy.deepcopy(p)
    rec = a.make_test_record(q, approved_at=SEEDED_APPROVE)
    q["fingerprint"] = "f" * 64
    put(appr, rec, name="f" * 64)
    prop.write_text(json.dumps(q))
    res = go(root, prop, appr, out)
    assert res["effective"] == "refused_by_gate" and 1 in res["audit_line"]["failed_rules"]


def test_non_hex_stored_fingerprint_is_not_used_as_a_path(env):
    root, p, prop, appr, out = env
    q = copy.deepcopy(p)
    q["fingerprint"] = "../../etc/passwd"
    prop.write_text(json.dumps(q))
    res = go(root, prop, appr, out)
    assert res["audit_line"]["approval_record"] is None and res["effective"] != "approve"


# R7: the two fingerprint implementations agree on edge inputs (both refuse)
def _variants(p):
    def m(f):
        q = copy.deepcopy(p)
        f(q)
        return q
    return {
        "id trailing newline": m(lambda q: q["postings"][0].__setitem__("id", q["postings"][0]["id"] + "\n")),
        "sha trailing newline": m(lambda q: q.__setitem__("spec_sha256", q["spec_sha256"] + "\n")),
        "arabic-indic digit in time": m(lambda q: q.__setitem__("created_at", "٢" + q["created_at"][1:])),
        "schema_version true": m(lambda q: q.__setitem__("schema_version", True)),
        "top-level recommendation": m(lambda q: q.__setitem__("recommendation", "x")),
        "NFC-duplicate approvers": m(lambda q: q.__setitem__("approvers", ["Café", "Café"])),
        "spec_version int": m(lambda q: q.__setitem__("spec_version", 4)),
        "candidate_ref list": m(lambda q: q.__setitem__("candidate_ref", ["x"])),
    }


@pytest.mark.parametrize("name", list(_variants({"postings": [{"id": ""}], "spec_sha256": "", "created_at": "x"})))
def test_both_implementations_refuse_edge_inputs(env, name):
    q = _variants(env[1])[name]
    with pytest.raises(canonical.ProposalFormatError):
        canonical.fingerprint(q)
    with pytest.raises(cf.CheckError):
        cf.fingerprint(q)
