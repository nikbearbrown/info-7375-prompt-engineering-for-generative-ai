"""Signed approvals (DECISIONS.md D4; readings 1-2 in CONTRACT.md).

An approval is a record whose fields are signed with OpenSSH (`ssh-keygen -Y sign`) by a passphrase-protected key that
only Siddi holds. The private key never enters this folder; only its public half is listed in `config/allowed_signers`.
`sign()` takes no passphrase: ssh-keygen asks for it in Siddi's own terminal, so it never passes through the agent.

The signed fields tie the approval to the exact proposal (its fingerprint, recomputed from the evidence, and when it
was created), the run, the decision and the time (D4: "tied to the exact proposal, run ID, decision, and timestamp").
Changing any of them breaks the signature.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

NAMESPACE = "info7375-js5-approval"          # ssh-keygen -n: a signature for this purpose verifies only for it
SIGNED_FIELDS = ("decision", "run_id", "fingerprint", "proposal_created_at", "seeded", "signed_at", "expires_at",
                 "approver", "note")
DECISIONS = ("approve", "refuse", "defer", "escalate", "revoke")
EXPIRY = timedelta(hours=24)


class SigningRefused(Exception):
    pass


def _keygen() -> str:
    exe = shutil.which("ssh-keygen")
    if not exe:
        raise SigningRefused("OpenSSH ssh-keygen was not found; signed approvals need it (README: toolchain)")
    return exe


def _iso(t: datetime) -> str:
    return t.isoformat(timespec="seconds")


def unsigned_record(decision: str, proposal: dict, approver: str, note: str = "", now: datetime | None = None) -> dict:
    """The record to be signed. Until a `signature` is added it never counts as an approval."""
    from . import gate                       # gate imports this module to verify; import here to avoid a cycle
    if decision not in DECISIONS:
        raise ValueError(decision)
    now = now or datetime.now(timezone.utc)
    return {"decision": decision, "run_id": proposal["run_id"], "fingerprint": gate.current_fingerprint(proposal),
            "proposal_created_at": proposal.get("created_at"), "seeded": gate.is_seeded(proposal),
            "signed_at": _iso(now), "expires_at": _iso(now + EXPIRY), "approver": approver, "note": note}


def payload(rec: dict) -> bytes:
    """The exact bytes that are signed: the signed fields as canonical JSON."""
    return json.dumps({k: rec.get(k) for k in SIGNED_FIELDS}, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def scrub(text: str) -> str:
    """Text without private folder paths, for messages and the refusal log (review finding 7, D22: "without exposing
    sensitive information"). Any quoted path, in any spelling ssh-keygen prints it (doubled backslashes included),
    becomes its file name; the home folder in its other spellings becomes ~."""
    text = re.sub(r'"(?:[^"]*[\\/])?([^"\\/]+)"', r'"\1"', str(text))
    home = Path.home()
    posix = home.as_posix()
    msys = f"/{posix[0].lower()}{posix[2:]}" if len(posix) > 2 and posix[1] == ":" else posix
    for spelling in (str(home).replace("\\", "\\\\"), str(home), posix, msys):
        text = text.replace(spelling, "~")
    return text


PASSPHRASE_REFUSED = "incorrect passphrase"     # what ssh-keygen says when a protected key is read with an empty one


def key_is_encrypted(key_path) -> bool:
    """True if the private key has a passphrase, False if it has none. Review finding 10a (Siddi, D22): "If the agent
    cannot establish whether a key is passphrase-protected, I want it to refuse signing with a clear explanation." Only
    ssh-keygen's own "incorrect passphrase" answer proves protection; any other failure (not a key, a .pub file, a
    permissions error) raises SigningRefused instead of being read as "protected"."""
    key = Path(key_path)
    if not key.is_file():
        raise SigningRefused(f"{key.name}: no such key file")
    r = subprocess.run([_keygen(), "-y", "-P", "", "-f", str(key)], capture_output=True, text=True)
    if r.returncode == 0:
        return False
    said = (r.stderr or r.stdout or "").strip()
    if PASSPHRASE_REFUSED in said.lower():
        return True
    first = said.splitlines()[0] if said else f"exit code {r.returncode}, no message"
    first = scrub(first.replace(str(key), key.name).replace(key.as_posix(), key.name))   # no folder path (finding 7)
    raise SigningRefused(f"cannot tell whether {key.name} is a passphrase-protected private key, so nothing is signed "
                         f"(ssh-keygen said: {first})")


def sign(data: bytes, key_path) -> str:
    """Sign `data` with the key; ssh-keygen prompts for the passphrase in the terminal. Returns the armored signature.
    Refuses a key without a passphrase (D4: "a passphrase-protected private key").

    Review finding 10b (Siddi, D24: "I want each approval to require deliberate interaction from me"): ssh-keygen
    signs through an ssh-agent that holds the key, with no passphrase typed. So the call gets SSH_AUTH_SOCK pointing at
    a socket that does not exist: no agent can be reached, and ssh-keygen must load the key file, which asks for its
    passphrase. Setting it (rather than removing it) also stops Windows' OpenSSH from trying its default agent pipe."""
    if not key_is_encrypted(key_path):
        raise SigningRefused(f"{Path(key_path).name}: this key has no passphrase; approvals must be signed with a "
                             "passphrase-protected key")
    with tempfile.TemporaryDirectory() as d:
        msg = Path(d) / "approval-payload"
        msg.write_bytes(data)
        env = {k: v for k, v in os.environ.items() if k not in ("SSH_AUTH_SOCK", "SSH_AGENT_PID")}
        env["SSH_AUTH_SOCK"] = str(Path(d) / "no-agent-is-used-for-approvals")
        r = subprocess.run([_keygen(), "-Y", "sign", "-f", str(key_path), "-n", NAMESPACE, str(msg)], env=env)
        sig = Path(f"{msg}.sig")
        if r.returncode != 0 or not sig.exists():
            raise SigningRefused(f"ssh-keygen did not sign (exit {r.returncode})")
        return sig.read_text(encoding="utf-8")


def verify(rec: dict, allowed_signers) -> tuple[bool, str]:
    """Does the record's signature verify, for its own signed fields, as made by its approver's key?"""
    sig = rec.get("signature")
    if not sig:
        return False, "no signature"
    if not allowed_signers or not Path(allowed_signers).is_file():
        return False, f"allowed signers file {allowed_signers!r} not found"
    approver = str(rec.get("approver") or "")
    if not approver or any(c.isspace() for c in approver):
        return False, f"approver {approver!r} cannot be a signing principal"
    with tempfile.TemporaryDirectory() as d:
        sig_file = Path(d) / "approval.sig"
        sig_file.write_text(sig, encoding="utf-8")
        r = subprocess.run([_keygen(), "-Y", "verify", "-f", str(allowed_signers), "-I", approver, "-n", NAMESPACE,
                            "-s", str(sig_file)], input=payload(rec), capture_output=True)
    if r.returncode == 0:
        return True, f"good signature by {approver}"
    return False, (r.stderr or r.stdout).decode("utf-8", "replace").strip() or f"ssh-keygen exit {r.returncode}"
