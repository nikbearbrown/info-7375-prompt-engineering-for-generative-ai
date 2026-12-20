"""agent.approve signs production records (D6). ssh-keygen and the key are faked; no real signing happens."""
from __future__ import annotations

import json
import subprocess
import types
from pathlib import Path

import pytest

from agent import approval as a
from agent import approve
from tests import fake_ssh
from tests.conftest import SEEDED_APPROVE, seeded_proposal, seeded_root

KEY = "AUTHORKEY"


@pytest.fixture
def setup(tmp_path, monkeypatch):
    root = seeded_root(tmp_path)
    allowed = tmp_path / "allowed-signers.txt"
    allowed.write_text(fake_ssh.allowed_line(KEY))
    monkeypatch.setattr(a, "ALLOWED_SIGNERS", allowed)
    fake_ssh.install(monkeypatch)
    proposal = seeded_proposal(root, test_mode=False)
    path = tmp_path / "proposal.json"
    path.write_text(json.dumps(proposal))
    return root, proposal, path, tmp_path / "approvals"


def answers(proposal, decision="approve"):
    fp = proposal["fingerprint"]
    out = [a.REAL_APPROVER, fp[:12], decision]
    for q in sorted(proposal["postings"], key=lambda q: (q["board"], q["id"])):
        out += sorted(q["flags"])
    return out


def run_cli(setup, *, signer, fingerprinter=lambda: approve.EXPECTED_KEY_FINGERPRINT, test_mode=False):
    root, proposal, path, approvals = setup
    lines, out = iter(a_ + "\n" for a_ in answers(proposal)), []
    rec_path = approve.run(path, approvals_dir=approvals, read=lambda: next(lines), write=out.append,
                           isatty=lambda: True, clock=lambda: SEEDED_APPROVE, test_mode=test_mode,
                           spec_path=root / "APPROVAL.md", signer=signer, fingerprinter=fingerprinter)
    return json.loads(Path(rec_path).read_text()), "".join(out)


def test_production_record_is_signed_and_verifies(setup):
    rec, out = run_cli(setup, signer=lambda payload: fake_ssh.sign(payload, KEY))
    assert rec["ssh_signature"].startswith(fake_ssh.BEGIN)
    assert a.verify_signature(rec, a.ALLOWED_SIGNERS)[0]
    assert "Signed with key fingerprint: QH5s4y7QelYwhtzaN8TeXi6yLhWr55EK6j1DlE/PpGA" in out
    assert "Signature check against allowed-signers.txt: verified" in out


def test_signed_payload_excludes_only_the_signature(setup):
    seen = []
    rec, _ = run_cli(setup, signer=lambda payload: seen.append(payload) or fake_ssh.sign(payload, KEY))
    assert seen == [a.signed_payload(rec)]
    assert seen[0].startswith(b"final-project-approval-record-v1\n")


def test_wrong_key_fingerprint_leaves_record_unsigned(setup):
    def never(payload):
        raise AssertionError("must not sign with an unexpected key")
    rec, out = run_cli(setup, signer=never, fingerprinter=lambda: "SHA256:someoneelse")
    assert "ssh_signature" not in rec and "NOT SIGNED" in out


def test_signing_failure_leaves_record_unsigned(setup):
    def fail(payload):
        raise approve.SigningError("ssh-keygen -Y sign exited 255: incorrect passphrase")
    rec, out = run_cli(setup, signer=fail)
    assert "ssh_signature" not in rec and "incorrect passphrase" in out


def test_test_mode_never_signs(setup):
    root, _, _, _ = setup
    tp = seeded_proposal(root)          # TEST proposal
    path = root / "test_proposal.json"
    path.write_text(json.dumps(tp))
    lines, out = iter(x + "\n" for x in [a.TEST_APPROVER, tp["fingerprint"][:12], "approve",
                                          *[f for q in sorted(tp["postings"], key=lambda q: (q["board"], q["id"]))
                                            for f in sorted(q["flags"])]]), []

    def never(payload):
        raise AssertionError("TEST records are never signed")
    rec_path = approve.run(path, approvals_dir=root / "tapprovals", read=lambda: next(lines), write=out.append,
                           isatty=lambda: True, clock=lambda: SEEDED_APPROVE, test_mode=True,
                           spec_path=root / "APPROVAL.md", signer=never)
    assert "ssh_signature" not in json.loads(Path(rec_path).read_text())


def test_ssh_sign_command_and_no_agent(tmp_path, monkeypatch):
    key = tmp_path / "final_project_approval"
    key.write_text("fake private key")
    monkeypatch.setenv("SSH_AUTH_SOCK", "/tmp/agent.sock")
    calls = []

    def fake_run(argv, **kw):
        calls.append((argv, kw))
        Path(argv[-1] + ".sig").write_text(fake_ssh.sign(Path(argv[-1]).read_bytes(), KEY))
        return types.SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
    monkeypatch.setattr(subprocess, "run", fake_run)
    sig = approve.ssh_sign(b"payload", key)
    argv, kw = calls[0]
    assert argv[:7] == ["/usr/bin/ssh-keygen", "-Y", "sign", "-f", str(key), "-n", "final-project-approval"]
    assert "SSH_AUTH_SOCK" not in kw["env"]
    assert "stdin" not in kw and "input" not in kw      # the passphrase prompt stays on the terminal
    assert sig.startswith(fake_ssh.BEGIN)


def test_ssh_sign_missing_key_or_failure_raises(tmp_path, monkeypatch):
    with pytest.raises(approve.SigningError):
        approve.ssh_sign(b"x", tmp_path / "nope")
    key = tmp_path / "k"
    key.write_text("k")
    monkeypatch.setattr(subprocess, "run",
                        lambda argv, **kw: types.SimpleNamespace(returncode=255, stdout=b"", stderr=b"bad passphrase"))
    with pytest.raises(approve.SigningError, match="bad passphrase"):
        approve.ssh_sign(b"x", key)


def test_key_fingerprint_parses_public_key(tmp_path, monkeypatch):
    key = tmp_path / "k"
    Path(str(key) + ".pub").write_text("ssh-ed25519 AAAA")
    calls = []

    def fake_run(argv, **kw):
        calls.append(argv)
        return types.SimpleNamespace(returncode=0, stdout=b"256 SHA256:abc comment (ED25519)\n", stderr=b"")
    monkeypatch.setattr(subprocess, "run", fake_run)
    assert approve.key_fingerprint(key) == "SHA256:abc"
    assert calls[0] == ["/usr/bin/ssh-keygen", "-l", "-E", "sha256", "-f", str(key) + ".pub"]
