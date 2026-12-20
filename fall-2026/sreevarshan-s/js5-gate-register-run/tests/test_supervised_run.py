"""Supervised run (APPROVAL.md 2.3, 5.2, 10, 14 C11-C13). Written before js5/supervised_run.py existed.

Synthetic TEST records only, in temporary folders.
"""
import copy
import json

import pytest

from js5 import approval as a
from js5 import supervised_run as sr
from tests.conftest import SEEDED_APPROVE, SEEDED_RUN, seeded_proposal, seeded_root, tree_state


@pytest.fixture
def env(tmp_path):
    root = seeded_root(tmp_path)
    p = seeded_proposal(root)
    prop = tmp_path / "proposal.json"
    prop.write_text(json.dumps(p, indent=2), encoding="utf-8")
    approvals, out = tmp_path / "approvals", tmp_path / "out"
    approvals.mkdir()
    out.mkdir()
    return root, p, prop, approvals, out


def put(approvals, rec, name=None):
    path = approvals / f"{name or rec['fingerprint']}.json"
    path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return path


def go(root, prop, approvals, out, now=SEEDED_RUN, test_mode=True):
    return sr.run(prop, root=root, approvals_dir=approvals, output_dir=out, now=now,
                  test_mode=test_mode, spec_path=root / "APPROVAL.md", label="pytest")


def audit(out):
    return [json.loads(x) for x in (out / "audit.jsonl").read_text(encoding="utf-8").splitlines()]


def test_valid_test_approval_writes_only_the_shortlist_and_audit(env):
    root, p, prop, approvals, out = env
    put(approvals, a.make_test_record(p, approved_at=SEEDED_APPROVE))
    res = go(root, prop, approvals, out)
    assert res["effective"] == "approve"
    assert sorted(x.name for x in out.iterdir()) == ["approved_shortlist.json", "audit.jsonl"]
    sl = json.loads((out / "approved_shortlist.json").read_text(encoding="utf-8"))
    assert sorted(e["id"] for e in sl["entries"]) == ["8224915", "8243617"]
    assert all(e["not_an_eligibility_claim"] is True and e["fingerprint"] == p["fingerprint"] for e in sl["entries"])
    assert all(e["action"] == "shortlist_for_manual_review" for e in sl["entries"])
    line = audit(out)[-1]
    assert line["event"] == "executed" and line["mode"] == "test" and len(line["written"]) == 2


def test_missing_approval_is_defer_and_writes_nothing_but_audit(env):
    root, p, prop, approvals, out = env
    res = go(root, prop, approvals, out)
    assert res["effective"] == "defer" and res["reason"] == "no approval record"
    assert sorted(x.name for x in out.iterdir()) == ["audit.jsonl"]


def test_missing_proposal_is_defer(env, tmp_path):
    root, p, prop, approvals, out = env
    res = go(root, tmp_path / "none.json", approvals, out)
    assert res["effective"] == "defer" and res["reason"] == "no proposal file"


@pytest.mark.parametrize("kind", ["changed_id", "expired", "stale", "tampered_source", "wrong_scope",
                                  "missing_ack", "production_mode", "malformed", "refuse_decision"])
def test_refusal_leaves_protected_outputs_unchanged(env, kind):
    root, p, prop, approvals, out = env
    rec = a.make_test_record(p, approved_at=SEEDED_APPROVE)
    now, test_mode = SEEDED_RUN, True
    if kind == "changed_id":
        q = copy.deepcopy(p)
        next(x for x in q["postings"] if x["id"] == "8243617")["id"] = "7983456"
        prop.write_text(json.dumps(q), encoding="utf-8")
    elif kind == "expired":
        now = p["expires_at"]
    elif kind == "stale":
        now = "2026-12-07T12:00:00Z"
    elif kind == "tampered_source":
        f = root / "inputs/js3/claim_labels.json"
        f.write_bytes(f.read_bytes() + b"\n")
    elif kind == "wrong_scope":
        rec["postings"].pop()
    elif kind == "missing_ack":
        rec["acknowledged_flags"]["stripe:8224915"] = []
    elif kind == "production_mode":
        test_mode = False
    elif kind == "malformed":
        rec = {"fingerprint": p["fingerprint"], "decision": "approve"}
    elif kind == "refuse_decision":
        rec = a.make_test_record(p, approved_at=SEEDED_APPROVE, decision="refuse")
    put(approvals, rec, name=p["fingerprint"])
    # a previous shortlist exists: it must stay byte-identical
    (out / "approved_shortlist.json").write_text('{"entries": []}\n', encoding="utf-8")
    before_out = tree_state(out)["approved_shortlist.json"]
    before_app = tree_state(approvals)
    res = go(root, prop, approvals, out, now=now, test_mode=test_mode)
    assert res["effective"] in ("refused_by_gate", "refuse")
    assert tree_state(out)["approved_shortlist.json"] == before_out
    assert tree_state(approvals) == before_app
    assert audit(out)[-1]["event"] == "not_executed" and audit(out)[-1]["written"] == []


def test_changed_proposal_with_updated_stored_fingerprint_finds_no_record(env):
    root, p, prop, approvals, out = env
    put(approvals, a.make_test_record(p, approved_at=SEEDED_APPROVE))
    from js5 import canonical
    q = copy.deepcopy(p)
    next(x for x in q["postings"] if x["id"] == "8243617")["id"] = "7983456"
    q["fingerprint"] = canonical.fingerprint(q)
    prop.write_text(json.dumps(q), encoding="utf-8")
    res = go(root, prop, approvals, out)
    assert res["effective"] == "defer" and not (out / "approved_shortlist.json").exists()


def test_replay_is_refused(env):
    root, p, prop, approvals, out = env
    put(approvals, a.make_test_record(p, approved_at=SEEDED_APPROVE))
    assert go(root, prop, approvals, out)["effective"] == "approve"
    before = (out / "approved_shortlist.json").read_bytes()
    second = go(root, prop, approvals, out)
    assert second["effective"] == "refused_by_gate" and second["verdict"]["failed"] == [14]
    assert (out / "approved_shortlist.json").read_bytes() == before


def test_conflicting_second_record_is_refused(env):
    root, p, prop, approvals, out = env
    put(approvals, a.make_test_record(p, approved_at=SEEDED_APPROVE))
    put(approvals, a.make_test_record(p, approved_at=SEEDED_APPROVE, decision="refuse"), name="other")
    res = go(root, prop, approvals, out)
    assert 10 in res["verdict"]["failed"]


def test_audit_is_append_only_with_basis(env):
    root, p, prop, approvals, out = env
    go(root, prop, approvals, out)
    first = (out / "audit.jsonl").read_text(encoding="utf-8")
    put(approvals, a.make_test_record(p, approved_at=SEEDED_APPROVE))
    go(root, prop, approvals, out)
    text = (out / "audit.jsonl").read_text(encoding="utf-8")
    # 3 lines: the defer run, then the "executing" intent line and the "executed" line (R4, audit-note)
    assert text.startswith(first) and len(text.splitlines()) == 3
    assert [json.loads(x)["event"] for x in text.splitlines()] == ["not_executed", "executing", "executed"]
    line = json.loads(text.splitlines()[-1])
    for k in ("time", "mode", "label", "proposal_sha256", "stored_fingerprint", "recomputed_fingerprint",
              "approval_record", "approval_record_sha256", "rules", "failed_rules", "decision",
              "effective_outcome", "event", "written"):
        assert k in line


def test_production_cli_refuses_a_backdated_clock(capsys):
    assert sr.main(["--proposal", "x.json", "--now", "2026-12-01T12:00:00Z"]) == 2
    assert "--now is only allowed with --test-mode" in capsys.readouterr().err


def test_production_defaults_are_the_real_folders():
    assert sr.PRODUCTION_APPROVALS.name == "approvals" and sr.PRODUCTION_OUTPUT.name == "output"


def test_pause_file_stops_a_valid_approval(env):
    root, p, prop, approvals, out = env
    put(approvals, a.make_test_record(p, approved_at=SEEDED_APPROVE))
    (root / "PAUSE").write_text("paused by the author\n", encoding="utf-8")
    res = go(root, prop, approvals, out)
    assert res["effective"] == "defer" and res["reason"].startswith("paused")
    assert not (out / "approved_shortlist.json").exists()
    (root / "PAUSE").unlink()
    assert go(root, prop, approvals, out)["effective"] == "approve"
