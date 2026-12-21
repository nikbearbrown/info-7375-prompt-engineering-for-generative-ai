"""Supervised run: act on a human decision, or do nothing (APPROVAL.md 2.3, 5.2, 10, 14 C11-C13).

    python3 -m js5.supervised_run --proposal PROPOSAL.json
        production: approvals/ and output/, real UTC clock, real records only
    python3 -m js5.supervised_run --proposal P --approvals DIR --output DIR --test-mode [--now T]
        test mode: TEST records only; --now is allowed only here

The only action it can take is appending the proposed postings to
<output>/approved_shortlist.json, and only when validation (js5.approval) returns
effective == "approve". Every run appends one line to <output>/audit.jsonl. No network.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from agent import approval, canonical

REPO = Path(__file__).resolve().parents[1]
PRODUCTION_APPROVALS = REPO / "approvals"
PRODUCTION_OUTPUT = REPO / "output"
SPEC = REPO / "APPROVAL.md"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


@contextmanager
def _locked_audit(output_dir: Path):
    """Open audit.jsonl for appending under an exclusive lock; the whole run happens inside it."""
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "audit.jsonl", "a", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield fh
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def read_audit_checked(output_dir: Path) -> tuple[list[dict], int]:
    """(lines, torn): a line that is not a JSON object (for example a torn write) is counted, not fatal (R5)."""
    path = Path(output_dir) / "audit.jsonl"
    if not path.is_file():
        return [], 0
    lines, torn = [], 0
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        try:
            obj = json.loads(raw)
        except ValueError:
            torn += 1
            continue
        if isinstance(obj, dict):
            lines.append(obj)
        else:
            torn += 1
    return lines, torn


def read_audit(output_dir: Path) -> list[dict]:
    return read_audit_checked(output_dir)[0]


def _shortlist_executions(output_dir: Path) -> list[dict]:
    """Shortlist entries as executed events, so a lost or torn audit line cannot allow a replay (R4)."""
    path = Path(output_dir) / "approved_shortlist.json"
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))["entries"] if path.is_file() else []
    except (ValueError, KeyError, TypeError):
        raise ValueError(f"{path} is unreadable; refusing to run (it may hold executed entries)")
    return [{"event": "executed", "recomputed_fingerprint": e.get("fingerprint"), "source": "shortlist"}
            for e in entries if isinstance(e, dict)]


_HEX64 = re.compile(r"[0-9a-f]{64}")


def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "UNREADABLE"


def run(proposal_path: Path, *, root: Path = REPO, approvals_dir: Path = PRODUCTION_APPROVALS,
        output_dir: Path = PRODUCTION_OUTPUT, now: str | None = None, test_mode: bool = False,
        spec_path: Path = SPEC, label: str = "") -> dict:
    proposal_path, approvals_dir, output_dir = Path(proposal_path), Path(approvals_dir), Path(output_dir)
    production_folders = {approvals_dir.resolve(), output_dir.resolve()} & \
        {PRODUCTION_APPROVALS.resolve(), PRODUCTION_OUTPUT.resolve()}
    if now is not None and production_folders:
        raise ValueError("an injected clock is never used with approvals/ or output/; production uses the real clock (R14)")
    if test_mode and production_folders:
        raise ValueError("test mode never uses approvals/ or output/")
    now = now or utc_now()
    with _locked_audit(output_dir) as audit_fh:
        line = {"time": now, "mode": "test" if test_mode else "production", "label": label,
                "proposal": str(proposal_path), "proposal_sha256": _sha(proposal_path),
                "stored_fingerprint": None, "recomputed_fingerprint": None,
                "approval_record": None, "approval_record_sha256": None,
                "rules": {}, "failed_rules": [], "decision": None, "effective_outcome": None,
                "reason": None, "event": "not_executed", "written": []}
        result = {"effective": None, "reason": None, "verdict": None, "audit_line": line}

        proposal = _load_json(proposal_path) if proposal_path.is_file() else None
        audit_lines, torn = read_audit_checked(output_dir)
        line["torn_audit_lines"] = torn
        if (REPO / "PAUSE").exists() or (Path(root) / "PAUSE").exists():   # the repository's PAUSE always applies (R6)
            line.update(effective_outcome="defer", reason="paused (PAUSE file present)")
        elif proposal is None:
            line.update(effective_outcome="defer", reason="no proposal file")
        elif not isinstance(proposal, dict):
            line.update(effective_outcome="refused_by_gate", reason="proposal unreadable", failed_rules=[0])
        else:
            stored = proposal.get("fingerprint")
            line["stored_fingerprint"] = stored
            rec_path = approvals_dir / f"{stored}.json" if isinstance(stored, str) and _HEX64.fullmatch(stored) else None
            record = None
            if rec_path is not None and rec_path.is_file():
                record = _load_json(rec_path)
                line.update(approval_record=str(rec_path), approval_record_sha256=_sha(rec_path))
            siblings = [_load_json(f) for f in sorted(approvals_dir.glob("*.json"))
                        if rec_path is None or f != rec_path] if approvals_dir.is_dir() else []
            verdict = approval.validate(proposal, None if record is None else record, now=now, root=Path(root),
                                        spec_path=Path(spec_path), test_mode=test_mode,
                                        audit_lines=audit_lines + _shortlist_executions(output_dir),
                                        sibling_records=siblings)
            result["verdict"] = verdict
            line.update(recomputed_fingerprint=verdict["recomputed_fingerprint"], rules=verdict["rules"],
                        failed_rules=verdict["failed"], decision=verdict["decision"],
                        effective_outcome=verdict["effective"])
            if record is None and not verdict["failed"]:
                line["reason"] = "no approval record"
            elif verdict["failed"]:
                line["reason"] = "rules failed: " + ", ".join(str(n) for n in verdict["failed"])
            else:
                line["reason"] = f"valid record, decision {verdict['decision']}"
            if verdict["authorized"]:
                # Intent line first, flushed to disk, so a crash before "executed" still blocks a replay (R4).
                intent = {**line, "event": "executing", "reason": "writing the shortlist"}
                audit_fh.write(json.dumps(intent, sort_keys=True, ensure_ascii=False) + "\n")
                audit_fh.flush()
                os.fsync(audit_fh.fileno())
                line["written"] = _write_shortlist(proposal, output_dir, now, test_mode,
                                                   verdict["recomputed_fingerprint"])
                line["event"] = "executed"
        result.update(effective=line["effective_outcome"], reason=line["reason"])
        audit_fh.write(json.dumps(line, sort_keys=True, ensure_ascii=False) + "\n")
        audit_fh.flush()
    return result


def _write_shortlist(proposal: dict, output_dir: Path, now: str, test_mode: bool, fingerprint: str) -> list[str]:
    path = output_dir / "approved_shortlist.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {
        "_comment": ("TEST shortlist from a TEST approval record: not a real approval" if test_mode else
                     "Local shortlist for manual review. Not an application, not an eligibility claim."),
        "entries": []}
    norm = canonical.normalized(proposal)
    written = []
    for q in norm["postings"]:
        data["entries"].append({
            "fingerprint": fingerprint, "written_at": now, "mode": "test" if test_mode else "production",
            "board": q["board"], "id": q["id"], "title": q["title"], "url": q["url"], "action": q["action"],
            "flags": q["flags"], "labels": q["evidence"].get("labels"),
            "not_an_eligibility_claim": True})
        written.append(f"{q['board']}:{q['id']}")
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)
    return written


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python3 -m js5.supervised_run")
    ap.add_argument("--proposal", required=True)
    ap.add_argument("--approvals")
    ap.add_argument("--output")
    ap.add_argument("--root", default=str(REPO))
    ap.add_argument("--now")
    ap.add_argument("--test-mode", action="store_true")
    ap.add_argument("--label", default="")
    try:
        args = ap.parse_args(argv)
    except SystemExit:
        return 2
    if args.now and not args.test_mode:
        print("--now is only allowed with --test-mode; production uses the real UTC clock", file=sys.stderr)
        return 2
    if not args.test_mode and Path(args.root).resolve() != REPO.resolve():
        print("--root is only allowed with --test-mode (R6)", file=sys.stderr)
        return 2
    if not args.test_mode and (args.approvals or args.output):
        print("production uses approvals/ and output/; other folders need --test-mode", file=sys.stderr)
        return 2
    if args.test_mode and not (args.approvals and args.output):
        print("--test-mode needs --approvals and --output (never the production folders)", file=sys.stderr)
        return 2
    if args.test_mode and {Path(args.approvals).resolve(), Path(args.output).resolve()} & \
            {PRODUCTION_APPROVALS.resolve(), PRODUCTION_OUTPUT.resolve()}:
        print("--test-mode may not use approvals/ or output/ themselves", file=sys.stderr)
        return 2
    res = run(Path(args.proposal), root=Path(args.root),
              approvals_dir=Path(args.approvals) if args.approvals else PRODUCTION_APPROVALS,
              output_dir=Path(args.output) if args.output else PRODUCTION_OUTPUT,
              now=args.now, test_mode=args.test_mode, label=args.label)
    print(json.dumps({"effective": res["effective"], "reason": res["reason"],
                      "failed_rules": res["audit_line"]["failed_rules"],
                      "written": res["audit_line"]["written"]}, indent=2))
    return 0
if __name__ == "__main__":
    sys.exit(main())
