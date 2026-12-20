"""Human approval CLI (APPROVAL.md 2.1 A3, 10).

    python3 -m agent.approve PROPOSAL.json

Run by the author, in their own terminal. Claude never runs it against a real proposal.

Final project (decision D6): after a production record is written, it is signed with the
author's dedicated key (~/.ssh/final_project_approval, never loaded into ssh-agent) using
`ssh-keygen -Y sign -n final-project-approval` over approval.signed_payload(record). The
armored signature is added as ssh_signature and the file is rewritten. ssh-keygen asks for
the key's passphrase on the terminal; SSH_AUTH_SOCK is removed so an agent cannot sign instead.
If signing fails or the key fingerprint is not the expected one, the record stays unsigned
and rule 16 refuses it. TEST records are never signed.

The CLI refuses unless stdin and stdout are both a TTY (Claude Code's shell is not). It shows
every posting, flag, the expiry, the source hashes and the fingerprint; asks the author to type
their name, the first 12 characters of the fingerprint, the decision, and (for approve) every
flag on every posting; takes approved_at from the clock; and writes approvals/<fingerprint>.json
without overwriting. Empty input or end of input records nothing: silence is never approval.

`run(..., test_mode=True)` is for tests and labelled demos only: it accepts scripted input and a
fake TTY, writes into the given folder, and always produces a TEST record (fixture: true,
reviewer TEST-FIXTURE-NOT-A-HUMAN) that production rejects. Production cannot be scripted:
it always uses the real sys.stdin/sys.stdout and their real isatty().
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from agent import approval, canonical, gate
from agent.supervised_run import utc_now

REPO = Path(__file__).resolve().parents[1]
APPROVALS = REPO / "approvals"
SPEC = REPO / "APPROVAL.md"
SIGNING_KEY = Path.home() / ".ssh" / "final_project_approval"
EXPECTED_KEY_FINGERPRINT = "SHA256:QH5s4y7QelYwhtzaN8TeXi6yLhWr55EK6j1DlE/PpGA"   # the author's key (D6)


class SigningError(Exception):
    pass


def _no_agent_env() -> dict:
    """The environment for ssh-keygen without SSH_AUTH_SOCK, so only the key file (and its passphrase) can sign."""
    return {k: v for k, v in os.environ.items() if k != "SSH_AUTH_SOCK"}


def key_fingerprint(key: Path = SIGNING_KEY) -> str:
    """'SHA256:...' of the signing key, read from its public half. Needs no passphrase."""
    pub = Path(str(key) + ".pub")
    target = pub if pub.is_file() else Path(key)
    if not target.is_file():
        raise SigningError(f"signing key {key} not found")
    proc = subprocess.run([approval.SSH_KEYGEN, "-l", "-E", "sha256", "-f", str(target)],
                          capture_output=True, timeout=10, env=_no_agent_env(), stdin=subprocess.DEVNULL)
    parts = proc.stdout.decode("utf-8", "replace").split()
    if proc.returncode != 0 or len(parts) < 2 or not parts[1].startswith("SHA256:"):
        raise SigningError(f"cannot read the key fingerprint: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return parts[1]


def ssh_sign(payload: bytes, key: Path = SIGNING_KEY) -> str:
    """Armored SSH signature of payload. ssh-keygen prompts for the passphrase on the terminal itself."""
    if not Path(key).is_file():
        raise SigningError(f"signing key {key} not found")
    with tempfile.TemporaryDirectory() as tmp:
        msg = Path(tmp) / "record.payload"
        msg.write_bytes(payload)
        proc = subprocess.run([approval.SSH_KEYGEN, "-Y", "sign", "-f", str(key), "-n", approval.SIGNATURE_NAMESPACE,
                               str(msg)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300,
                              env=_no_agent_env())
        sig = Path(str(msg) + ".sig")
        if proc.returncode != 0 or not sig.is_file():
            raise SigningError(f"ssh-keygen -Y sign exited {proc.returncode}: "
                               f"{proc.stderr.decode('utf-8', 'replace').strip()}")
        return sig.read_text(encoding="utf-8")


class Abort(Exception):
    pass


def _ask(prompt: str, read, write) -> str:
    write(prompt)
    line = read()
    if line is None or line == "":
        raise Abort("no input: nothing recorded (silence is never approval)")
    return line.rstrip("\n").strip()


def run(proposal_path: Path, *, approvals_dir: Path, read, write, isatty, clock=utc_now,
        test_mode: bool, spec_path: Path = SPEC, signer=ssh_sign, fingerprinter=key_fingerprint) -> Path:
    if not isatty():
        raise Abort("stdin and stdout must be an interactive terminal; refusing")
    if test_mode and Path(approvals_dir).resolve() == APPROVALS.resolve():
        raise Abort("test mode never writes into approvals/")
    proposal = json.loads(Path(proposal_path).read_text(encoding="utf-8"))
    fp = canonical.fingerprint(proposal)        # raises on a malformed proposal
    if proposal.get("fingerprint") != fp:
        raise Abort("the proposal's stored fingerprint does not match its content; it was changed. Refusing")
    approver = approval.TEST_APPROVER if test_mode else approval.REAL_APPROVER
    if proposal["approvers"] != [approver]:
        raise Abort(f"this proposal's approver is {proposal['approvers']}; this mode records for {approver!r}")
    norm = canonical.normalized(proposal)
    now = clock()
    late = canonical.parse_time(now) >= canonical.parse_time(norm["expires_at"])
    stale = not gate.is_fresh(norm["source_snapshot"]["liveness_started_at"], now)
    spec_ok = Path(spec_path).is_file() and canonical.sha256_file(spec_path) == norm["spec_sha256"]

    w = write
    w(("TEST MODE: this records a TEST fixture, not a human approval.\n" if test_mode else "") +
      f"Proposal {proposal_path}\nFingerprint {fp}\nCreated {norm['created_at']}  Expires {norm['expires_at']}\n"
      f"Evidence started {norm['source_snapshot']['liveness_started_at']}\n")
    for rel, sha in sorted(norm["source_snapshot"]["files"].items()):
        w(f"  source {rel} {sha}\n")
    for q in sorted(norm["postings"], key=lambda q: q["queue_position"]):
        w(f"[{q['queue_position']}] {q['board']}:{q['id']}  {q['title']}\n    {q['url']}\n"
          f"    flags: {', '.join(q['flags']) or 'none'}\n")
    w("Being shortlisted is not a claim of eligibility, work authorization or sponsorship.\n")
    if not test_mode:
        w("NOTE (D6): after you decide, the record is signed with ~/.ssh/final_project_approval; ssh-keygen "
          "will ask for that key's passphrase. An unsigned record is refused by rule 16.\n")
    if late or stale or not spec_ok:
        w(f"WARNING: expired={late} stale_evidence={stale} spec_changed={not spec_ok}. An approval cannot be "
          "valid; only refuse, defer or escalate can be recorded.\n")

    name = _ask(f"Type your name as the approver ({approver}): ", read, w)
    if name != approver:
        raise Abort("name does not match the proposal's approver; nothing recorded")
    if _ask("Type the first 12 characters of the fingerprint: ", read, w) != fp[:12]:
        raise Abort("fingerprint prefix does not match; nothing recorded")
    decision = _ask("Decision (approve / refuse / defer / escalate): ", read, w).lower()
    if decision not in approval.DECISIONS:
        raise Abort(f"unknown decision {decision!r}; nothing recorded")
    if decision == "approve" and (late or stale or not spec_ok):
        raise Abort("approve is not possible for an expired, stale or out-of-spec proposal; nothing recorded")
    # Rule 9 applies to every record, so every decision asks for each flag by name (APPROVAL.md 10).
    acks, question = {}, None
    for q in norm["postings"]:
        k = approval.key(q["board"], q["id"])
        acks[k] = []
        for flag in q["flags"]:
            if _ask(f"{k}: type the flag '{flag}' to acknowledge it: ", read, w) != flag:
                raise Abort(f"flag {flag} on {k} not acknowledged; nothing recorded")
            acks[k].append(flag)
    if decision == "escalate":
        question = _ask("Question to resolve before a new proposal: ", read, w)

    record = {
        **({"_comment": "TEST FIXTURE written by agent.approve in test mode; not a human approval"} if test_mode else {}),
        "fingerprint": fp, "decision": decision, "reviewer": approver, "approved_at": clock(),
        "expires_at": norm["expires_at"], "source_snapshot": norm["source_snapshot"],
        "postings": approval.scope(norm), "acknowledged_flags": acks, "question": question,
        "recorded_by": approval.TEST_RECORDER if test_mode else approval.TTY_RECORDER, "fixture": bool(test_mode),
    }
    approvals_dir = Path(approvals_dir)
    approvals_dir.mkdir(parents=True, exist_ok=True)
    path = approvals_dir / f"{fp}.json"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        raise Abort(f"{path} already exists; records are never overwritten") from None
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    w(f"Recorded {decision} in {path}.\n")
    if not test_mode:
        _sign_record(path, record, signer, fingerprinter, w)
    w("Commit it with git yourself.\n")
    return path


def _sign_record(path: Path, record: dict, signer, fingerprinter, w) -> bool:
    """Sign the written record and rewrite it with ssh_signature. On any failure it stays unsigned."""
    try:
        fp = fingerprinter()
        if fp != EXPECTED_KEY_FINGERPRINT:
            raise SigningError(f"key fingerprint {fp} is not the expected {EXPECTED_KEY_FINGERPRINT}")
        sig = signer(approval.signed_payload(record))
    except (SigningError, OSError, subprocess.SubprocessError) as exc:
        w(f"NOT SIGNED: {exc}. The record stays unsigned and rule 16 will refuse it.\n")
        return False
    signed = {**record, approval.SIGNATURE_FIELD: sig}
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(signed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    w(f"Signed with key fingerprint: {fp.removeprefix('SHA256:')}\n")
    ok, detail = approval.verify_signature(signed, approval.ALLOWED_SIGNERS)
    w(f"Signature check against allowed-signers.txt: {'verified' if ok else 'FAILED'}: {detail}\n")
    return True


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("usage: python3 -m agent.approve PROPOSAL.json   (run it yourself, in a terminal)", file=sys.stderr)
        return 2

    def read():
        line = sys.stdin.readline()
        return line if line.strip() else ""

    try:
        run(Path(args[0]), approvals_dir=APPROVALS, read=read, write=lambda s: (sys.stdout.write(s), sys.stdout.flush()),
            isatty=lambda: sys.stdin.isatty() and sys.stdout.isatty(), test_mode=False)
    except (Abort, canonical.ProposalFormatError, OSError, ValueError) as exc:
        print(f"NOT RECORDED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
