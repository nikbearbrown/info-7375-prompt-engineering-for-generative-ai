"""S7: approve the exact proposal, then commit it to state/memory.json (PLAN.md section 2, S7).

approve  writes approvals/<proposal-hash>.json. It is run only after the student has explicitly authorized
         this exact run's proposal. It is a local record, not cryptographic proof of identity.
commit   rechecks the audit, the report and proposal hashes, the approval, and the baseline revision/hash,
         then commits through the versioned store (lock, reread, compare, atomic replace).

Exit codes: 0 committed · 2 refused (no approval, hash mismatch, audit not passed) · 5 stale write rejected
· 6 lock busy (retryable; no forced unlock).
"""
from __future__ import annotations

import json
from pathlib import Path

from .canon import bytes_hash, doc_hash, utc_now, write_json
from .store import LockBusy, StaleWrite


def _load(run_dir: Path):
    status = json.loads((run_dir / "status.json").read_text())
    audit = json.loads((run_dir / "final-audit.json").read_text())
    hashes = json.loads((run_dir / "hashes.json").read_text()) if (run_dir / "hashes.json").exists() else None
    return status, audit, hashes


def _verify(run_dir: Path):
    status, audit, hashes = _load(run_dir)
    if status["status"] not in ("awaiting-approval", "partial-awaiting-approval") or not audit["passed"] or hashes is None:
        return None, f"run status is {status['status']!r}; only a complete run with a passed audit can be approved"
    report = (run_dir / "report.md").read_bytes()
    proposal = json.loads((run_dir / "proposed-memory.json").read_text())
    if bytes_hash(report) != hashes["report_sha256"]:
        return None, "report.md changed after the audit"
    if doc_hash(proposal) != hashes["proposal_hash"]:
        return None, "proposed-memory.json changed after the audit"
    return (hashes, proposal), None


def approve(root: Path, run_id: str, student: str, statement: str) -> int:
    run_dir = Path(root) / "runs" / run_id
    got, why = _verify(run_dir)
    if why:
        print(f"refused: {why}")
        return 2
    hashes, _ = got
    rec = {"student": student, "utc": utc_now(), "run_id": run_id, "statement": statement,
           "expected_base_revision": hashes["baseline_revision"], "expected_base_hash": hashes["baseline_hash"],
           "proposal_hash": hashes["proposal_hash"], "report_sha256": hashes["report_sha256"],
           "note": "local approval record written by `python3 -m agent4 approve`; not proof of identity"}
    write_json(Path(root) / "approvals" / f"{hashes['proposal_hash']}.json", rec)
    print(f"approval recorded: approvals/{hashes['proposal_hash']}.json")
    return 0


def commit(root: Path, run_id: str, store) -> int:
    root = Path(root)
    run_dir = root / "runs" / run_id
    got, why = _verify(run_dir)
    result = {"utc": utc_now(), "run_id": run_id}
    if why:
        result.update(result="refused", why=why)
        write_json(run_dir / "commit-result.json", result)
        print(f"refused: {why}")
        return 2
    hashes, proposal = got
    apath = root / "approvals" / f"{hashes['proposal_hash']}.json"
    if not apath.exists():
        result.update(result="refused", why="no approval record for this exact proposal hash")
        write_json(run_dir / "commit-result.json", result)
        print("refused: no approval for this exact proposal")
        return 2
    appr = json.loads(apath.read_text())
    if (appr["proposal_hash"], appr["report_sha256"], appr["expected_base_revision"], appr["expected_base_hash"]) != (
            hashes["proposal_hash"], hashes["report_sha256"], hashes["baseline_revision"], hashes["baseline_hash"]):
        result.update(result="refused", why="approval does not match this proposal, report or baseline")
        write_json(run_dir / "commit-result.json", result)
        print("refused: approval mismatch")
        return 2
    try:
        ev = store.commit(proposal, hashes["baseline_revision"], hashes["baseline_hash"], actor=f"S7 commit {run_id}")
    except StaleWrite as exc:
        result.update(result="stale-write-rejected", why=str(exc), current_revision=exc.current_revision)
        write_json(run_dir / "commit-result.json", result)
        print(f"rejected: {exc}")
        return 5
    except LockBusy as exc:
        result.update(result="lock-busy", why=str(exc))
        write_json(run_dir / "commit-result.json", result)
        print(f"lock busy: {exc}")
        return 6
    result.update(result="committed", event=ev, approval=f"approvals/{apath.name}")
    write_json(run_dir / "commit-result.json", result)
    print(f"committed: memory revision {ev['revision']}")
    return 0
