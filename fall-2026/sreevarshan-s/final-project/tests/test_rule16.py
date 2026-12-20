"""Rule 16 (final project, D6): a production record authorizes only with a verifying ssh_signature.
ssh-keygen is faked (tests/fake_ssh.py); nothing here runs the real binary or uses the author's key."""
from __future__ import annotations

import copy

import pytest

from agent import approval as a
from tests import fake_ssh
from tests.conftest import SEEDED_APPROVE, SEEDED_RUN, seeded_proposal, seeded_root

AUTHOR_KEY, OTHER_KEY = "AUTHORKEY", "OTHERKEY"


@pytest.fixture
def env(tmp_path, monkeypatch):
    root = seeded_root(tmp_path)
    allowed = tmp_path / "allowed-signers.txt"
    allowed.write_text(fake_ssh.allowed_line(AUTHOR_KEY))
    fake = fake_ssh.install(monkeypatch)
    return root, allowed, fake


def production_record(proposal: dict) -> dict:
    """The record js5/agent.approve writes in production, built directly (no TTY in tests)."""
    rec = a.make_test_record(proposal, approved_at=SEEDED_APPROVE)
    rec.pop("_comment")
    rec.update(reviewer=a.REAL_APPROVER, recorded_by=a.TTY_RECORDER, fixture=False)
    return rec


def signed(rec: dict, key=AUTHOR_KEY, namespace="final-project-approval") -> dict:
    return {**rec, "ssh_signature": fake_ssh.sign(a.signed_payload(rec), key, namespace)}


def validate(root, proposal, record, allowed, test_mode=False):
    return a.validate(proposal, record, now=SEEDED_RUN, root=root, spec_path=root / "APPROVAL.md",
                      test_mode=test_mode, allowed_signers=allowed)


def rule(verdict, n):
    return verdict["rules"][str(n)]


# ---------------------------------------------------------------- verify_signature

def test_valid_signature_verifies(env):
    root, allowed, fake = env
    rec = signed(production_record(seeded_proposal(root, test_mode=False)))
    ok, detail = a.verify_signature(rec, allowed)
    assert ok, detail
    argv = fake.calls[-1]["argv"]
    assert argv[:3] == ["/usr/bin/ssh-keygen", "-Y", "verify"]
    assert argv[3:9] == ["-f", str(allowed), "-I", "author", "-n", "final-project-approval"]
    assert fake.calls[-1]["input"] == a.signed_payload(rec)


def test_missing_signature_fails_without_calling_ssh_keygen(env):
    root, allowed, fake = env
    ok, detail = a.verify_signature(production_record(seeded_proposal(root, test_mode=False)), allowed)
    assert not ok and "no ssh_signature" in detail
    assert fake.calls == []


@pytest.mark.parametrize("field,value", [("decision", "refuse"), ("approved_at", "2026-12-01T12:31:00Z"),
                                         ("postings", []), ("acknowledged_flags", {}),
                                         ("fingerprint", "0" * 64), ("_comment", "added after signing")])
def test_tampered_record_fails(env, field, value):
    root, allowed, _ = env
    rec = signed(production_record(seeded_proposal(root, test_mode=False)))
    rec[field] = value
    ok, detail = a.verify_signature(rec, allowed)
    assert not ok and "incorrect signature" in detail


def test_wrong_key_fails(env):
    root, allowed, _ = env
    rec = signed(production_record(seeded_proposal(root, test_mode=False)), key=OTHER_KEY)
    ok, detail = a.verify_signature(rec, allowed)
    assert not ok and "not in allowed signers" in detail


def test_wrong_namespace_fails(env):
    root, allowed, _ = env
    rec = signed(production_record(seeded_proposal(root, test_mode=False)), namespace="git")
    assert not a.verify_signature(rec, allowed)[0]


@pytest.mark.parametrize("content", ["", "   \n"])
def test_empty_allowed_signers_fails_without_calling_ssh_keygen(env, content):
    root, allowed, fake = env
    allowed.write_text(content)
    rec = signed(production_record(seeded_proposal(root, test_mode=False)))
    ok, detail = a.verify_signature(rec, allowed)
    assert not ok and "missing or empty" in detail and fake.calls == []


def test_not_armored_and_missing_binary_fail_closed(env, monkeypatch):
    root, allowed, _ = env
    rec = production_record(seeded_proposal(root, test_mode=False))
    assert not a.verify_signature({**rec, "ssh_signature": "abc"}, allowed)[0]

    def boom(*args, **kw):
        raise FileNotFoundError("ssh-keygen")
    monkeypatch.setattr(a.subprocess, "run", boom)
    ok, detail = a.verify_signature(signed(rec), allowed)
    assert not ok and "FileNotFoundError" in detail


# ---------------------------------------------------------------- validate(): rule 16 with rules 0-15

def test_signed_production_record_authorizes(env):
    root, allowed, _ = env
    proposal = seeded_proposal(root, test_mode=False)
    v = validate(root, proposal, signed(production_record(proposal)), allowed)
    assert v["failed"] == [] and v["authorized"] is True and v["effective"] == "approve"
    assert rule(v, 16)["pass"] and "signature verified" in rule(v, 16)["detail"]


def test_unsigned_production_record_refused_by_rule16_only(env):
    root, allowed, _ = env
    proposal = seeded_proposal(root, test_mode=False)
    v = validate(root, proposal, production_record(proposal), allowed)
    assert v["failed"] == [16] and v["effective"] == "refused_by_gate"
    assert rule(v, 16)["detail"].startswith(a.AUTHENTICITY_REFUSAL)


def test_tampered_record_refused(env):
    root, allowed, _ = env
    proposal = seeded_proposal(root, test_mode=False)
    rec = signed(production_record(proposal))
    rec["acknowledged_flags"] = copy.deepcopy(rec["acknowledged_flags"])
    rec["approved_at"] = "2026-12-01T12:45:00Z"      # still valid for rule 3, but not what was signed
    v = validate(root, proposal, rec, allowed)
    assert v["failed"] == [16] and not v["authorized"]


def test_wrong_key_record_refused(env):
    root, allowed, _ = env
    proposal = seeded_proposal(root, test_mode=False)
    v = validate(root, proposal, signed(production_record(proposal), key=OTHER_KEY), allowed)
    assert v["failed"] == [16] and not v["authorized"]


def test_changed_shortlist_cannot_reuse_signed_approval(env):
    """The instructor's JS5 point: a valid signed approval does not carry over to changed posting content."""
    root, allowed, _ = env
    proposal = seeded_proposal(root, test_mode=False)
    rec = signed(production_record(proposal))
    changed = copy.deepcopy(proposal)
    changed["postings"][0]["title"] += " (changed)"
    v = validate(root, changed, rec, allowed)
    assert 1 in v["failed"] and rule(v, 16)["pass"] and not v["authorized"]
    # Re-pointing the record at the changed proposal breaks the signature instead.
    from agent import canonical
    changed["fingerprint"] = canonical.fingerprint(changed)
    rec2 = {**rec, "fingerprint": changed["fingerprint"]}
    v2 = validate(root, changed, rec2, allowed)
    assert 16 in v2["failed"] and not v2["authorized"]


def test_signature_does_not_bypass_other_rules(env):
    root, allowed, _ = env
    proposal = seeded_proposal(root, test_mode=False)
    rec = production_record(proposal)
    rec["reviewer"] = "claude"                       # rule 4
    v = validate(root, proposal, signed(rec), allowed)
    assert rule(v, 16)["pass"] and 4 in v["failed"] and not v["authorized"]
    fixture = signed({**production_record(proposal), "fixture": True})   # rule 6
    assert 6 in validate(root, proposal, fixture, allowed)["failed"]


def test_non_string_signature_fails_rule0(env):
    root, allowed, _ = env
    proposal = seeded_proposal(root, test_mode=False)
    v = validate(root, proposal, {**production_record(proposal), "ssh_signature": 5}, allowed)
    assert v["failed"] == [0]


# ---------------------------------------------------------------- test mode unchanged

def test_test_mode_rule16_unchanged_and_never_calls_ssh_keygen(env):
    root, allowed, fake = env
    proposal = seeded_proposal(root)
    v = validate(root, proposal, a.make_test_record(proposal, approved_at=SEEDED_APPROVE), allowed, test_mode=True)
    assert v["authorized"] and rule(v, 16) == {"pass": True, "detail": a.AUTHENTICITY_TEST, "rule": a.RULES[16]}
    assert fake.calls == []


def test_signed_test_record_still_refused_in_production(env):
    root, allowed, _ = env
    proposal = seeded_proposal(root)
    v = validate(root, proposal, signed(a.make_test_record(proposal, approved_at=SEEDED_APPROVE)), allowed)
    assert {4, 5, 6} <= set(v["failed"]) and not v["authorized"]
