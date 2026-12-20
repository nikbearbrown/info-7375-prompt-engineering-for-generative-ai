"""Independent check of a proposal and an approval record. It does not import agent/ at all.

    python3 controlled_failure_check.py --proposal P.json --record R.json
                                        [--allowed-signers allowed-signers.txt] [--now YYYY-MM-DDTHH:MM:SSZ]

It recomputes the proposal fingerprint with its own code (APPROVAL.md section 3: drop "fingerprint", drop "_*" and
"recommendation" keys, NFC strings, collapse title whitespace, sort approvers, flags and postings, then
sha256(b"js5-proposal-v1\\n" + compact sorted JSON)). It rebuilds the bytes the author signs
(b"final-project-approval-record-v1\\n" + compact sorted JSON of the record without ssh_signature) and
calls /usr/bin/ssh-keygen -Y verify directly. It reports each check and the rule that would catch a failure.
It covers rules 1, 3, 4, 5, 6, 12 and 16 only. Rules that need the evidence files (2, 8, 13) and the audit
log (14) are left to agent/approval.py. Exit 0 means every check passed, 1 means at least one failed.
It writes nothing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

SSH_KEYGEN = "/usr/bin/ssh-keygen"
NAMESPACE = "final-project-approval"
PRINCIPAL = "author"
PROPOSAL_PREFIX = b"js5-proposal-v1\n"
RECORD_PREFIX = b"final-project-approval-record-v1\n"
AUTHOR = "Sreevarshan Sathiyamurthy"
TTY_RECORDER = "js5.approve (tty)"


def _clean(v):
    if isinstance(v, str):
        return unicodedata.normalize("NFC", v)
    if isinstance(v, list):
        return [_clean(x) for x in v]
    if isinstance(v, dict):
        return {unicodedata.normalize("NFC", k): _clean(x) for k, x in v.items()
                if not k.startswith("_") and k != "recommendation"}
    return v


def fingerprint(proposal: dict) -> str:
    p = _clean({k: v for k, v in proposal.items() if k != "fingerprint"})
    p["approvers"] = sorted(p["approvers"])
    for q in p["postings"]:
        q["title"] = " ".join(q["title"].split())
        q["flags"] = sorted(q["flags"])
    p["postings"] = sorted(p["postings"], key=lambda q: (q["board"], q["id"]))
    body = json.dumps(p, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(PROPOSAL_PREFIX + body.encode("utf-8")).hexdigest()


def signed_bytes(record: dict) -> bytes:
    body = {k: v for k, v in record.items() if k != "ssh_signature"}
    return RECORD_PREFIX + json.dumps(body, sort_keys=True, separators=(",", ":"),
                                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def ssh_verify(record: dict, allowed: Path) -> tuple[bool, str]:
    sig = record.get("ssh_signature")
    if not isinstance(sig, str) or not sig.strip():
        return False, "record has no ssh_signature; ssh-keygen -Y verify not called (nothing to verify)"
    if not allowed.is_file() or not allowed.read_text(encoding="utf-8").strip():
        return False, f"{allowed} is missing or empty; ssh-keygen -Y verify not called"
    with tempfile.TemporaryDirectory() as tmp:
        sp = Path(tmp) / "record.sig"
        sp.write_text(sig if sig.endswith("\n") else sig + "\n", encoding="utf-8")
        cmd = [SSH_KEYGEN, "-Y", "verify", "-f", str(allowed), "-I", PRINCIPAL, "-n", NAMESPACE, "-s", str(sp)]
        try:
            proc = subprocess.run(cmd, input=signed_bytes(record), capture_output=True, timeout=10)
        except (OSError, subprocess.SubprocessError) as exc:
            return False, f"ssh-keygen could not run: {exc}"
    out = (proc.stdout + proc.stderr).decode("utf-8", "replace").strip()
    shown = " ".join(cmd[:-1] + ["<sigfile>"])
    return proc.returncode == 0, f"`{shown}` exited {proc.returncode}: {out}"


def scope(p: dict) -> list:
    return sorted([q["board"], q["id"]] for q in p["postings"])


def check(proposal: dict, record: dict, allowed: Path, now: str) -> list[tuple[int, bool, str]]:
    recomputed = fingerprint(proposal)
    stored = proposal.get("fingerprint")
    t = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    results = [
        (1, record.get("fingerprint") == recomputed == stored,
         f"recomputed {recomputed}; stored {stored}; record {record.get('fingerprint')}"),
        (3, t(proposal["created_at"]) <= t(record["approved_at"]) < t(proposal["expires_at"]) and
         t(now) < t(proposal["expires_at"]),
         f"created {proposal['created_at']}, approved {record['approved_at']}, expires {proposal['expires_at']}, "
         f"now {now}"),
        (4, proposal.get("approvers") == [AUTHOR] and record.get("reviewer") == AUTHOR,
         f"approvers {proposal.get('approvers')}, reviewer {record.get('reviewer')!r}"),
        (5, record.get("recorded_by") == TTY_RECORDER, f"recorded_by {record.get('recorded_by')!r}"),
        (6, record.get("fixture") is False, f"fixture {record.get('fixture')!r}"),
        (12, record.get("expires_at") == proposal["expires_at"] and sorted(record.get("postings", [])) == scope(proposal)
         and record.get("source_snapshot") == proposal["source_snapshot"], "record scope vs proposal"),
    ]
    ok, detail = ssh_verify(record, allowed)
    results.append((16, ok, detail))
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 controlled_failure_check.py")
    ap.add_argument("--proposal", required=True)
    ap.add_argument("--record", required=True)
    ap.add_argument("--allowed-signers", default="allowed-signers.txt")
    ap.add_argument("--now", default=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    a = ap.parse_args(argv)
    proposal = json.loads(Path(a.proposal).read_text(encoding="utf-8"))
    record = json.loads(Path(a.record).read_text(encoding="utf-8"))
    results = check(proposal, record, Path(a.allowed_signers), a.now)
    print(f"independent check (no agent/ import)\n  proposal {a.proposal}\n  record   {a.record}\n  now      {a.now}")
    for n, ok, detail in results:
        print(f"  {'PASS' if ok else 'FAIL'} rule {n:>2}: {detail}")
    failed = [n for n, ok, _ in results if not ok]
    sig_ok = next(ok for n, ok, _ in results if n == 16)
    print(f"signature would {'PASS' if sig_ok else 'FAIL'}")
    if failed:
        why = {1: "the proposal changed after approval, or the record names another proposal",
               3: "the approval is outside the proposal's window or the proposal has expired",
               4: "the reviewer or approver is not the author", 5: "not recorded by the TTY approval CLI",
               6: "a TEST fixture record is never valid in production",
               12: "the record's scope differs from the proposal",
               16: "no SSH signature from a key in allowed-signers.txt over this exact record"}
        print("caught by: " + "; ".join(f"rule {n} ({why[n]})" for n in failed))
        return 1
    print("every checked rule passes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
