"""The human gate: proposal, fingerprint, and the export checks E1-E6 (CONTRACT.md > The human gate)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

MAX_AGE = timedelta(days=7)
ISO = "%Y-%m-%dT%H:%M:%SZ"


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def fingerprint(prop: dict) -> str:
    """sha256 over every field of the proposal except the fingerprint itself (v2, review finding 5:
    v1 covered only suite, scorecard and the two shas, so the summary lines sf.approve shows could be edited)."""
    body = {k: v for k, v in prop.items() if k != "fingerprint"}
    return hashlib.sha256(canonical(body).encode()).hexdigest()


def duplicate_ids(suite: list) -> list:
    seen, dup = set(), set()
    for t in suite:
        (dup if t["id"] in seen else seen).add(t["id"])
    return sorted(dup)


def build_proposal(report: dict, created_at: str) -> dict:
    if report["exit"] in ("error", "paused"):
        raise ValueError(f"run ended {report['exit']!r}: nothing to propose")
    if not report["suite"]:
        raise ValueError("run produced an empty suite: nothing to propose")
    if duplicate_ids(report["suite"]):
        raise ValueError(f"duplicate test ids {duplicate_ids(report['suite'])}: refusing to propose")
    prop = {"run_id": report["run_id"], "created_at": created_at, "proposer": report["proposer"],
            "loop_exit": report["exit"], "loop_reason": report["reason"],
            "data_sha": report["data_sha"], "catalogue_dev_sha": report["catalogue_dev_sha"],
            "suite": report["suite"], "scorecard": {t["id"]: report["scorecard"][t["id"]] for t in report["suite"]},
            "dev_caught": report["caught"], "dev_uncaught": report["uncaught"]}
    if report.get("revision"):
        prop["revision"] = report["revision"]
    prop["fingerprint"] = fingerprint(prop)
    return prop


def _parse(ts: str) -> datetime:
    return datetime.strptime(ts, ISO).replace(tzinfo=timezone.utc)


def latest_for(approvals: list, fp: str):
    rows = [a for a in approvals if a.get("fingerprint") == fp]
    return rows[-1] if rows else None


def export_checks(prop: dict, expected_fp: str, approvals: list, owners: dict, now: str,
                  rescored: dict, paused: bool) -> list:
    """Every failed check, each {'code', 'detail'}. Empty list = export may proceed."""
    out = []

    def fail(code, detail):
        out.append({"code": code, "detail": detail})

    a = latest_for(approvals, expected_fp)
    if a is None:
        fail("E1", f"no approval row for fingerprint {expected_fp[:12]}")
    else:
        if a.get("decision") != "approve":
            fail("E1", f"latest decision for {expected_fp[:12]} is {a.get('decision')!r}, not 'approve'")
        if a.get("approver") not in owners.get("approvers", []):
            fail("E1", f"approver {a.get('approver')!r} is not in owners.json")
        if a.get("simulated"):
            fail("E1", "simulated approval: never accepted for export")
    fp_now = fingerprint(prop)
    if fp_now != expected_fp:
        fail("E2", f"proposal.json now fingerprints to {fp_now[:12]}, approved was {expected_fp[:12]}: "
                   "it was edited after approval")
    if rescored != prop["scorecard"]:
        diffs = sorted(t for t in set(rescored) | set(prop["scorecard"])
                       if rescored.get(t) != prop["scorecard"].get(t))
        fail("E3", f"re-running the suite now gives different counts for {diffs}: what the approver saw is no longer true")
    if a is not None:
        missing = sorted({t["id"] for t in prop["suite"]} - set(a.get("reviewed") or []))
        if missing:
            fail("E4", f"not marked reviewed by the approver: {missing}")
        try:
            age = _parse(now) - _parse(a["at"])
            if age >= MAX_AGE or age < timedelta(0):
                fail("E5", f"approval at {a['at']} is {age} old (limit {MAX_AGE})")
        except (KeyError, ValueError):
            fail("E5", f"approval time {a.get('at')!r} unreadable")
    if paused:
        fail("E6", "PAUSE file present")
    if duplicate_ids(prop["suite"]):
        fail("E7", f"duplicate test ids {duplicate_ids(prop['suite'])}: export would silently drop tests")
    return out
