"""Fingerprint rules (APPROVAL.md 3, 4 and 14). Written before js5/canonical.py existed."""
import copy
import hashlib
import json
from pathlib import Path

import pytest

from js5 import canonical as c
from js5 import check_fingerprint as chk

FIX = Path(__file__).parent / "fixtures"
GOLDEN = json.loads((FIX / "golden_proposal.json").read_text(encoding="utf-8"))
GOLDEN_DIGEST = (FIX / "golden_proposal.sha256").read_text(encoding="utf-8").strip()


def golden():
    return copy.deepcopy(GOLDEN)


def fp(p):
    return c.fingerprint(p)


# ---------------------------------------------------------------- golden vector

def test_golden_vector_digest():
    assert fp(golden()) == GOLDEN_DIGEST


def test_independent_checker_agrees_on_golden_vector():
    assert chk.fingerprint(golden()) == GOLDEN_DIGEST


def test_golden_canonical_bytes_by_hand():
    """A tiny proposal whose canonical form is written out by hand, hashed with hashlib only."""
    p = {
        "schema_version": 1, "spec_version": "0.4", "spec_sha256": "a" * 64,
        "candidate_ref": "priya-nair-fictional", "approvers": ["TEST-FIXTURE-NOT-A-HUMAN"],
        "created_at": "2026-12-01T12:00:00Z", "expires_at": "2026-12-02T12:00:00Z",
        "source_snapshot": {"files": {"f": "b" * 64}, "liveness_started_at": "2026-11-30T16:59:42Z"},
        "attention_budget": 10,
        "postings": [{"board": "stripe", "ats": "greenhouse", "id": "1", "title": " A  B ",
                      "url": "https://x.org/1", "action": "shortlist_for_manual_review",
                      "evidence": {}, "flags": ["gone_twin"], "queue_position": 1}],
    }
    by_hand = (
        '{"approvers":["TEST-FIXTURE-NOT-A-HUMAN"],"attention_budget":10,'
        '"candidate_ref":"priya-nair-fictional","created_at":"2026-12-01T12:00:00Z",'
        '"expires_at":"2026-12-02T12:00:00Z","postings":[{"action":"shortlist_for_manual_review",'
        '"ats":"greenhouse","board":"stripe","evidence":{},"flags":["gone_twin"],"id":"1",'
        '"queue_position":1,"title":"A B","url":"https://x.org/1"}],"schema_version":1,'
        '"source_snapshot":{"files":{"f":"' + "b" * 64 + '"},"liveness_started_at":"2026-11-30T16:59:42Z"},'
        '"spec_sha256":"' + "a" * 64 + '","spec_version":"0.4"}'
    ).encode("utf-8")
    assert c.canonical_bytes(p) == by_hand
    assert fp(p) == hashlib.sha256(b"js5-proposal-v1\n" + by_hand).hexdigest()
    assert chk.fingerprint(p) == fp(p)


def test_checker_does_not_import_the_generator():
    import ast
    tree = ast.parse((Path(c.__file__).parent / "check_fingerprint.py").read_text(encoding="utf-8"))
    mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    mods |= {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not any(m.startswith("js5") or "canonical" in m for m in mods), mods
    assert mods <= {"__future__", "hashlib", "json", "re", "sys", "unicodedata", "datetime", "pathlib"}, mods


# ---------------------------------------------------------------- normalization

def test_key_order_and_posting_order_do_not_matter():
    a, b = golden(), golden()
    b["postings"].reverse()
    b = dict(reversed(list(b.items())))
    assert fp(a) == fp(b)


def test_flag_and_approver_order_do_not_matter():
    a, b = golden(), golden()
    b["postings"][0]["flags"].reverse()
    assert fp(a) == fp(b)


def test_title_whitespace_does_not_matter_but_case_does():
    a, b = golden(), golden()
    b["postings"][0]["title"] = "Machine Learning Engineer, Radar"
    assert fp(a) == fp(b)
    b["postings"][0]["title"] = "machine learning engineer, radar"
    assert fp(a) != fp(b)


def test_nfc_normalization():
    a, b = golden(), golden()
    b["postings"][0]["evidence"]["note"] = "Café"  # precomposed
    assert fp(a) == fp(b)


def test_excluded_fields_do_not_matter():
    a, b = golden(), golden()
    b["fingerprint"] = "other"
    b["_comment"] = "other"
    b["postings"][0]["recommendation"] = "other"
    b["postings"][1]["_note"] = "x"
    assert fp(a) == fp(b)


def test_null_and_missing_differ():
    a, b = golden(), golden()
    del b["postings"][1]["evidence"]["missing"]
    assert fp(a) != fp(b)


def test_non_ascii_is_utf8_not_escaped():
    assert "Café".encode("utf-8") in c.canonical_bytes(golden())


# ---------------------------------------------------------------- changed proposal

def test_changed_posting_id_with_identical_title_changes_fingerprint():
    a, b = golden(), golden()
    b["postings"][0]["id"] = "7983456"  # same title "Machine Learning Engineer, Radar", different posting
    assert b["postings"][0]["title"] == a["postings"][0]["title"]
    assert fp(a) != fp(b)
    assert chk.fingerprint(a) != chk.fingerprint(b)


@pytest.mark.parametrize("change", [
    lambda p: p["postings"].pop(),                                              # scope
    lambda p: p["postings"][0].update(board="databricks", ats="greenhouse"),     # scope
    lambda p: p["postings"][0]["flags"].remove("gone_twin"),                     # flags
    lambda p: p.update(expires_at="2026-12-02T11:59:59Z"),                       # expiry
    lambda p: p.update(created_at="2026-12-01T12:00:01Z"),
    lambda p: p["source_snapshot"]["files"].update({"inputs/js3/claim_labels.json": "2" * 64}),  # source hash
    lambda p: p["source_snapshot"].update(liveness_started_at="2026-11-30T16:59:43Z"),
    lambda p: p.update(spec_sha256="1" * 64),                                     # spec binding
    lambda p: p.update(approvers=["Sreevarshan Sathiyamurthy"]),
    lambda p: p["postings"][0]["evidence"]["labels"].update(us_location="insufficient"),
    lambda p: p["postings"][0].update(url="https://example.org/jobs/7983456"),
    lambda p: p["postings"][0].update(queue_position=3),
    lambda p: p.update(candidate_ref="someone-else"),
])
def test_any_hashed_change_changes_fingerprint(change):
    a, b = golden(), golden()
    change(b)
    assert fp(a) != fp(b)
    assert chk.fingerprint(b) == fp(b)


# ---------------------------------------------------------------- malformed input

@pytest.mark.parametrize("change,match", [
    (lambda p: p["postings"][0].update(id=8243617), "id"),
    (lambda p: p["postings"][0].update(id=" 8243617"), "id"),
    (lambda p: p["postings"][0].update(id="08243617"), "id"),
    (lambda p: p["postings"][1].update(id="8243617", board="stripe"), "duplicate"),
    (lambda p: p.update(created_at="2026-12-01T12:00:00+00:00"), "time"),
    (lambda p: p.update(created_at="2026-12-01 12:00:00Z"), "time"),
    (lambda p: p.update(created_at="2026-12-01T12:00:00.5Z"), "time"),
    (lambda p: p.update(created_at="2026-02-30T12:00:00Z"), "time"),
    (lambda p: p.update(expires_at="2026-12-01T12:00:00Z"), "expires_at"),
    (lambda p: p["postings"][0]["evidence"].update(liveness_checked_at="yesterday"), "time"),
    (lambda p: p["postings"][1]["evidence"].update(count=3.0), "float"),
    (lambda p: p.update(attention_budget=10.0), "float"),
    (lambda p: p["postings"][1]["evidence"].update(bad=float("nan")), "float"),
    (lambda p: p["postings"][0].update(action="apply"), "action"),
    (lambda p: p["postings"][0].update(action="send_email"), "action"),
    (lambda p: p["postings"][0]["flags"].append("eligible"), "flag"),
    (lambda p: p["postings"][0]["flags"].append("gone_twin"), "flag"),
    (lambda p: p.update(extra_field=1), "unknown"),
    (lambda p: p["postings"][0].update(apply_url="https://x"), "unknown"),
    (lambda p: p.pop("expires_at"), "missing"),
    (lambda p: p["postings"][0].pop("flags"), "missing"),
    (lambda p: p["postings"][0].update(board="acme"), "board"),
    (lambda p: p["postings"][0].update(ats="lever"), "ats"),
    (lambda p: p["postings"][0].update(url="http://example.org/x"), "url"),
    (lambda p: p.update(approvers=[]), "approvers"),
    (lambda p: p.update(approvers=["a", "a"]), "approvers"),
    (lambda p: p.update(attention_budget=11), "attention_budget"),
    (lambda p: p["source_snapshot"]["files"].update(x="not-a-hash"), "sha256"),
    (lambda p: p.update(postings=[]), "postings"),
    (lambda p: p["postings"][1].update(queue_position=2), "queue_position"),
    (lambda p: p["postings"][1]["evidence"].update({1: "x"}), "key"),
    (lambda p: p["postings"][1]["evidence"].update(t=(1, 2)), "type"),
])
def test_malformed_proposals_are_refused(change, match):
    p = golden()
    change(p)
    with pytest.raises(c.ProposalFormatError, match=match):
        c.fingerprint(p)
    with pytest.raises(chk.CheckError):
        chk.fingerprint(p)


def test_lever_id_must_be_lowercase_uuid():
    p = golden()
    p["postings"][1].update(board="spotify", ats="lever", id="186B763A-2A61-4563-8813-FF6B40C9C8A7")
    with pytest.raises(c.ProposalFormatError, match="id"):
        c.fingerprint(p)
    p["postings"][1]["id"] = "186b763a-2a61-4563-8813-ff6b40c9c8a7"
    assert len(c.fingerprint(p)) == 64


def test_nfc_key_collision_is_refused():
    p = golden()
    p["postings"][1]["evidence"].update({"Café": 1, "Café": 2})
    with pytest.raises(c.ProposalFormatError, match="key"):
        c.fingerprint(p)


def test_input_is_not_mutated():
    p = golden()
    before = json.dumps(p, sort_keys=True)
    c.fingerprint(p)
    chk.fingerprint(p)
    assert json.dumps(p, sort_keys=True) == before


def test_checker_cli_on_golden_file(capsys):
    assert chk.main([str(FIX / "golden_proposal.json"), "--expect", GOLDEN_DIGEST]) == 0
    assert chk.main([str(FIX / "golden_proposal.json"), "--expect", "0" * 64]) == 1
    assert GOLDEN_DIGEST in capsys.readouterr().out
