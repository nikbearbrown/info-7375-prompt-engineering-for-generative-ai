"""Shared fixtures for the contract tests (tests/test_contract_*.py), written before implementation.

Everything here is synthetic: posting keys, titles and hashes are made up for the tests and are not real postings.
Signing uses throwaway ed25519 keys made by OpenSSH's ssh-keygen in a temporary folder; the passphrase below exists
only for these tests and protects nothing real.
"""
from __future__ import annotations

import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

KEYGEN = shutil.which("ssh-keygen")
TEST_PASSPHRASE = "test-only passphrase, protects nothing"
PRINCIPAL = "siddi-kommuri"
T0 = datetime(2026, 12, 18, 15, 0, tzinfo=timezone.utc)
BOARDS = ["Canva:smartrecruiters", "notion:ashby", "stripe:greenhouse"]


def cand(key: str, **kw) -> dict:
    """One synthetic candidate with every field the gate reads. Defaults: both judges agree, live, fields present."""
    board, pid = key.split(":", 1)
    base = {"key": key, "board": board, "id": pid, "system": "greenhouse", "role": "new",
            "title": "Data Engineer", "location": "Remote (US)", "url": f"https://example.invalid/{pid}",
            "rules_verdict": "keep", "rules_score": 5, "claude_verdict": "relevant",
            "liveness": "live", "liveness_checked_at": "2026-12-18T14:55:00+00:00",
            "content_sha256": "a" * 64, "escalation_text": None}
    base.update(kw)
    return base


def cfg(allowed_signers: Path | str | None = None) -> dict:
    c = {"attention_budget": 10, "approvers": [PRINCIPAL], "disagreement": "defer"}
    if allowed_signers is not None:
        c["allowed_signers"] = str(allowed_signers)
    return c


def make_key(folder: Path, name: str = "approval_key", passphrase: str = TEST_PASSPHRASE) -> Path:
    key = folder / name
    subprocess.run([KEYGEN, "-q", "-t", "ed25519", "-N", passphrase, "-C", "contract-test", "-f", str(key)],
                   check=True, capture_output=True)
    return key


def allowed_signers(folder: Path, key: Path, principal: str = PRINCIPAL, namespace: str = "") -> Path:
    pub = " ".join(Path(f"{key}.pub").read_text(encoding="utf-8").split()[:2])
    f = folder / "allowed_signers"
    f.write_text(f'{principal} namespaces="{namespace}" {pub}\n', encoding="utf-8")
    return f


def ssh_sign(folder: Path, key: Path, data: bytes, namespace: str, passphrase: str = TEST_PASSPHRASE) -> str:
    """Sign `data` the way a person would with ssh-keygen; -P is used ONLY here, so tests need no terminal."""
    msg = folder / "message-to-sign"
    sig = folder / "message-to-sign.sig"
    if sig.exists():
        sig.unlink()
    msg.write_bytes(data)
    subprocess.run([KEYGEN, "-Y", "sign", "-f", str(key), "-n", namespace, "-P", passphrase, str(msg)],
                   check=True, capture_output=True)
    return sig.read_text(encoding="utf-8")
