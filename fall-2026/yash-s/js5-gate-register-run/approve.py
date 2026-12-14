#!/usr/bin/env python3
"""My approval command (APPROVAL.md section 3). The ONLY code that writes approval records.

    python3 approve.py --proposal prop-<run> --approver "Yash Saraf" --confirm <12 hex> \\
        --decide anthropic:123=approve --decide openai:abc=defer ...           (at most 10 decisions)
    python3 approve.py --proposal prop-<run> --approver "Yash Saraf" --revoke <n> --reason "<why>"
    python3 approve.py --record-advice anthropic:123 --approver "Yash Saraf" --outcome proceed|do-not-proceed \\
        --advice "<who said what>" --date YYYY-MM-DD

Records are create-only and never edited:
  approvals/<proposal-id>.<n>.json          one per review batch, my decisions
  approvals/<proposal-id>.<n>.revoked.json  a revocation (the approval stays on disk)
  escalations/<board>_<id>.<k>.json         advice I recorded for an escalated posting
Every write is appended to shortlist/log.jsonl. `--confirm` proves WHICH proposal version I approved;
it does not prove who typed the command (APPROVAL.md section 3). Refuses while paused.
"""
import argparse
import datetime
import hashlib
import json
import os
import sys
from pathlib import Path

import fingerprint as FP
import pause as PAUSE

HERE = Path(__file__).resolve().parent
MAX_DECISIONS = 10
DECISIONS = ("approve", "refuse", "defer", "escalate")
APPROVAL_HOURS = 24


class Refused(Exception):
    pass


def now_dt():
    return datetime.datetime.now(datetime.timezone.utc)


def iso(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def config(root):
    return json.loads((Path(root) / "config" / "gate.json").read_text(encoding="utf-8"))


def log(root, rec):
    p = Path(root) / "shortlist" / "log.jsonl"
    p.parent.mkdir(exist_ok=True)
    fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, (json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


def write_new(path, obj):
    path.parent.mkdir(exist_ok=True)
    with open(path, "x", encoding="utf-8") as f:             # create-only: never overwritten
        f.write(json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    return path


def load_proposal(root, proposal_id):
    return json.loads((Path(root) / "proposals" / f"{proposal_id}.json").read_text(encoding="utf-8"))


def next_n(root, proposal_id):
    ns = [int(p.name[len(proposal_id) + 1:].split(".")[0]) for p in (Path(root) / "approvals").glob(f"{proposal_id}.*.json")
          if not p.name.endswith(".revoked.json")]
    return max(ns, default=0) + 1


def record_decisions(proposal_id, approver, confirm, decisions, root=HERE, now=None):
    """Write approvals/<id>.<n>.json for one review batch. Checks here are a convenience; the gate re-checks all."""
    PAUSE.require_not_paused(root)
    now = now or now_dt()
    cfg = config(root)
    if approver not in cfg["approvers"]:
        raise Refused(f"{approver!r} is not an allowed approver (P1)")
    prop = load_proposal(root, proposal_id)
    fp = FP.proposal_fingerprint(prop)
    if confirm != fp[:12]:
        raise Refused(f"--confirm {confirm!r} does not match this proposal's fingerprint prefix {fp[:12]!r} (P2)")
    if now >= parse_iso(prop["expires_at"]):
        raise Refused(f"the proposal expired at {prop['expires_at']} (P4)")
    if not decisions or len(decisions) > MAX_DECISIONS:
        raise Refused(f"a review batch has 1 to {MAX_DECISIONS} decisions; got {len(decisions)} (P5)")
    keys = {it["key"]: it for it in prop["items"]}
    for k, d in decisions.items():
        if k not in keys:
            raise Refused(f"{k} is not a proposed item of {proposal_id} (skipped and escalated items cannot be decided here)")
        if d not in DECISIONS:
            raise Refused(f"{k}: decision {d!r} is not one of {DECISIONS}")
    n = next_n(root, proposal_id)
    rec = {"proposal_id": proposal_id, "n": n, "proposal_fingerprint": fp, "confirm": confirm, "approver": approver,
           "approved_at": iso(now), "scope": prop["scope"], "observation_date": prop["scope"]["observation_date"],
           "expires_at": iso(min(now + datetime.timedelta(hours=APPROVAL_HOURS), parse_iso(prop["expires_at"]))),
           "decisions": dict(sorted(decisions.items())),
           "item_fingerprints": {k: FP.item_fingerprint(keys[k]) for k in sorted(decisions)}}
    path = write_new(Path(root) / "approvals" / f"{proposal_id}.{n}.json", rec)
    log(root, {"t": iso(now), "event": "approval recorded", "file": f"approvals/{path.name}", "by": approver,
               "decisions": rec["decisions"]})
    return path


def revoke(proposal_id, n, approver, reason, root=HERE, now=None):
    PAUSE.require_not_paused(root)
    now = now or now_dt()
    if approver not in config(root)["approvers"]:
        raise Refused(f"{approver!r} is not an allowed approver")
    ap = Path(root) / "approvals" / f"{proposal_id}.{n}.json"
    if not ap.is_file():
        raise Refused(f"there is no approval {ap.name}")
    rec = {"proposal_id": proposal_id, "n": n, "approval_file": f"approvals/{ap.name}",
           "approval_sha256": hashlib.sha256(ap.read_bytes()).hexdigest(), "revoked_at": iso(now), "by": approver, "reason": reason}
    path = write_new(Path(root) / "approvals" / f"{proposal_id}.{n}.revoked.json", rec)
    log(root, {"t": iso(now), "event": "revocation recorded", "file": f"approvals/{path.name}", "by": approver, "reason": reason})
    return path


def record_advice(key, approver, outcome, advice, date, root=HERE, now=None):
    """Advice for an escalated posting. It affects only a NEW proposal (APPROVAL.md section 4)."""
    PAUSE.require_not_paused(root)
    now = now or now_dt()
    if approver not in config(root)["approvers"]:
        raise Refused(f"{approver!r} is not an allowed approver")
    if outcome not in ("proceed", "do-not-proceed"):
        raise Refused("--outcome must be proceed or do-not-proceed")
    stem = key.replace(":", "_")
    k = 1 + max([int(p.name.rsplit(".", 2)[1]) for p in (Path(root) / "escalations").glob(f"{stem}.*.json")], default=0)
    rec = {"key": key, "outcome": outcome, "advice": advice, "date": date, "recorded_by": approver, "recorded_at": iso(now)}
    path = write_new(Path(root) / "escalations" / f"{stem}.{k}.json", rec)
    log(root, {"t": iso(now), "event": "advice recorded", "file": f"escalations/{path.name}", "key": key, "outcome": outcome})
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description="My approval command.")
    ap.add_argument("--proposal")
    ap.add_argument("--approver", required=True)
    ap.add_argument("--confirm")
    ap.add_argument("--decide", action="append", default=[], metavar="KEY=DECISION")
    ap.add_argument("--revoke", type=int, metavar="N")
    ap.add_argument("--reason", default="")
    ap.add_argument("--record-advice", metavar="KEY")
    ap.add_argument("--outcome")
    ap.add_argument("--advice")
    ap.add_argument("--date")
    ap.add_argument("--root", default=str(HERE),
                    help="the project folder whose records to read and write (default: this one). Used for my decision on a "
                         "PM1 demonstration copy, e.g. --root demo/controlled-failure/mutated: only that folder is written")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    try:
        if not (root / "config" / "gate.json").is_file():
            raise Refused(f"{root} is not a project folder (no config/gate.json)")
        if a.record_advice:
            path = record_advice(a.record_advice, a.approver, a.outcome, a.advice or "", a.date or "", root=root)
        elif a.revoke is not None:
            path = revoke(a.proposal, a.revoke, a.approver, a.reason, root=root)
        else:
            decisions = dict(d.rsplit("=", 1) for d in a.decide)
            path = record_decisions(a.proposal, a.approver, a.confirm or "", decisions, root=root)
    except (PAUSE.Paused, Refused, FileExistsError, FileNotFoundError, ValueError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(f"written: {path.relative_to(HERE) if HERE in path.parents else path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
