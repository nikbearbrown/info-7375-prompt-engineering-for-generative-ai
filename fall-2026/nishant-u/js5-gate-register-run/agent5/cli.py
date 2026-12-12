"""python -m agent5 propose | review | approve | refuse | defer | escalate | revoke | evaluate

Offline only: every command reads saved files and writes only under approved/ (or prints).
Times default to the current UTC time read here, at the command, and are passed into the gate.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from agent5 import attention, evaluate, gate, proposal as proposal_mod

ROOT = Path(__file__).resolve().parents[1]


def _now(value):
    if value:
        t = datetime.fromisoformat(value)
        if t.tzinfo is None:
            sys.exit(f"--now/--created-at needs a time zone: {value!r}")
        return t
    return datetime.now(timezone.utc)


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _print(obj):
    print(json.dumps(obj, indent=2, ensure_ascii=False))


# --- propose / review ----------------------------------------------------------------------------
def cmd_propose(a):
    gate.require_not_paused(a.root)
    run = proposal_mod.run_info(Path(a.root) / "runs" / a.run_id)
    p = proposal_mod.build(_load(Path(a.root) / a.memory), run, _now(a.created_at))
    fp = gate.fingerprint(p)
    out = gate.approved_dir(a.root) / "proposals" / f"{a.run_id}-{fp[:12]}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(p, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    _print({"proposal": str(out.relative_to(a.root)), "entries": len(p["entries"]), "fingerprint": fp,
            "expires_at": p["expires_at"]})


def cmd_review(a):
    """Show the reviewed batch (at most the budget, round-robin order) and its fingerprint. A yes covers
    this batch only (APPROVAL.md amendment, 2026-12-12); the deferred entries need their own review."""
    p = _load(a.proposal)
    q = attention.queue(p["entries"], a.budget)
    b = attention.batch(p, a.budget)
    fp = gate.fingerprint(b)
    print(f"Proposal {a.proposal}\nRun {p['run_id']} ({p['run_date']}); scope {', '.join(p['scope']['boards'])}")
    print(f"Created {p['created_at']}; expires {p['expires_at']}")
    print(f"Batch fingerprint {fp}\nTo approve this batch, type these 12 characters: {fp[:12]}")
    print(f"Order: {q['order']}\nShown: {len(q['shown'])} of {len(p['entries'])} (budget {q['budget']})\n")
    for i, e in enumerate(q["shown"], 1):
        print(f"--- entry {i}: {e['key']}")
        print(json.dumps(e, indent=2, ensure_ascii=False))
    if q["deferred"]:
        print(f"\nNot in this batch and not approved by a yes to it ({len(q['deferred'])}), by key:")
        for k in q["deferred"]:
            print(f"  {k}")


# --- approve -------------------------------------------------------------------------------------
def cmd_approve(a):
    """Record the decision against the batch as reviewed, then rebuild the proposal from the current memory
    at the effect boundary, take its batch the same way, and write approved/<id>.md only if the gate's
    check passes there. The deferred entries are never part of the approval."""
    shown_proposal = _load(a.proposal)
    shown = attention.batch(shown_proposal, a.budget)
    now = _now(a.now)
    decision = {"decision_id": a.decision_id, "approved": True, "approver": a.approver,
                "typed_prefix": a.typed_prefix, "fingerprint": gate.fingerprint(shown),
                "recorded_at": now.isoformat(), "proposal_file": str(a.proposal)}
    if not gate.safe_id(a.decision_id):
        sys.exit(f"refused: decision_id {a.decision_id!r} is not a safe file name")
    rec = gate.approved_dir(a.root) / "decisions" / f"{a.decision_id}.json"
    rec.parent.mkdir(parents=True, exist_ok=True)
    try:
        gate.consume(rec, json.dumps(decision, indent=2, sort_keys=True) + "\n")
    except FileExistsError:
        sys.exit(f"refused: a decision {a.decision_id!r} is already recorded")
    run = proposal_mod.run_info(Path(a.root) / "runs" / shown["run_id"])
    fresh = attention.batch(
        proposal_mod.build(_load(Path(a.root) / a.memory), run, datetime.fromisoformat(shown["created_at"])), a.budget)
    try:
        path = gate.write_approved(a.root, fresh, decision, now)
    except gate.GateRefused as e:
        _print({"outcome": "refused by the gate", "reasons": e.reasons, "decision": str(rec.relative_to(a.root))})
        sys.exit(1)
    _print({"outcome": "approved", "file": str(Path(path).relative_to(a.root)), "fingerprint": decision["fingerprint"]})


# --- refuse / defer / escalate / revoke ------------------------------------------------------------
def cmd_outcome(a):
    details = {k: v for k, v in vars(a).items() if k in ("reason", "entries", "condition", "checker", "by", "to", "question") and v}
    try:
        _print(gate.record(a.root, a.cmd, _load(a.proposal), _now(a.now), **details))
    except ValueError as e:
        sys.exit(f"not recorded: {e}")


def cmd_revoke(a):
    try:
        _print(gate.revoke(a.root, a.decision_id, a.by, a.reason, _now(a.now)))
    except ValueError as e:
        sys.exit(f"not recorded: {e}")


# --- evaluate ------------------------------------------------------------------------------------
def _saved_jobs(root):
    """The latest saved copy of every posting, from the raw list bodies (JS2 out/ and JS4 runs/)."""
    found = {}
    bodies = list(Path(root).glob("runs/*/W-*/raw/*.body")) + list(Path(root).glob("out/**/raw/*.body"))
    for body in bodies:
        meta_path = body.with_name(body.name[:-len(".body")] + ".meta.json")
        if not meta_path.exists():
            continue
        meta = _load(meta_path)
        if meta.get("http_status") != 200:
            continue
        system, board = body.name.split("-", 1)[1][:-len(".body")].split("-", 1)
        try:
            jobs = json.loads(body.read_bytes()).get("jobs") or []
        except (ValueError, AttributeError):
            continue
        for job in jobs:
            key = f"{system}:{board}:{job.get('id')}"
            if key not in found or meta["fetched_at"] > found[key][0]:
                found[key] = (meta["fetched_at"], system, board, job)
    return found


def _per_job(root):
    """The latest saved per-job record that has an HTTP status. Records marked "unchecked" (beyond the
    per-job budget) carry no status and no time, so they are not liveness evidence and are skipped."""
    latest = {}
    for path in Path(root).glob("runs/*/W-*/checks.json"):
        for r in _load(path):
            if not r.get("key") or r.get("http_status") is None or not r.get("checked_at"):
                continue
            if r["key"] not in latest or r["checked_at"] > latest[r["key"]]["checked_at"]:
                latest[r["key"]] = r
    return latest


def candidates_from_memory(root, keys, memory):
    from agent3 import filter as flt
    skills = flt.shipped_skills(_load(Path(root) / "data" / "resume.example.json"))
    jobs, checks = _saved_jobs(root), _per_job(root)
    out = []
    for key in keys:
        rec = memory["postings"].get(key)
        if rec is None:
            sys.exit(f"{key} is not in memory")
        c = {"key": key, "title": rec.get("title"), "location": None, "text": None, "status": rec.get("status"),
             "per_job_status": (checks.get(key) or {}).get("http_status"),
             "filter_verdict": rec.get("filter_verdict"), "filter_rule": None, "constructed": False}
        if key in jobs:
            _, system, board, job = jobs[key]
            posting = flt.make_posting(system, board, job)
            v = flt.evaluate(posting, skills, version=2)
            c.update(location=posting["location"], text=posting["text"], filter_rule=v["rule"])
        out.append(c)
    return out


def cmd_evaluate(a):
    gate.require_not_paused(a.root)
    cands = []
    if a.keys:
        cands += candidates_from_memory(a.root, a.keys, _load(Path(a.root) / a.memory))
    if a.cases:
        cands += _load(a.cases)              # constructed candidates, each labeled "constructed": true
    if not cands:
        sys.exit("nothing to evaluate: give --keys and/or --cases")
    results = [evaluate.judge(c) for c in cands]
    skipped = sum(r["outcome"] == "skip" for r in results)
    _print({"results": results, "evaluated": len(results), "skipped": skipped,
            "skip_rate": round(skipped / len(results), 4)})


# --- parser --------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m agent5")
    ap.add_argument("--root", default=str(ROOT), help="the JS5 folder (default: this one)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("propose", help="build a proposal from memory and one saved run")
    p.add_argument("--run-id", required=True)
    p.add_argument("--memory", default="memory/memory.json")
    p.add_argument("--created-at")
    p.set_defaults(fn=cmd_propose)

    p = sub.add_parser("review", help="show the fingerprint and the entries within the attention budget")
    p.add_argument("--proposal", required=True)
    p.add_argument("--budget", type=int, default=attention.BUDGET)
    p.set_defaults(fn=cmd_review)

    p = sub.add_parser("approve", help="record a decision and write approved/<id>.md if the gate passes")
    p.add_argument("--proposal", required=True)
    p.add_argument("--decision-id", required=True)
    p.add_argument("--approver", required=True)
    p.add_argument("--typed-prefix", required=True)
    p.add_argument("--budget", type=int, default=attention.BUDGET)
    p.add_argument("--memory", default="memory/memory.json")
    p.add_argument("--now")
    p.set_defaults(fn=cmd_approve)

    for name, fields in (("refuse", (("--reason", True), ("--entries", False))),
                         ("defer", (("--condition", True), ("--checker", True), ("--by", True))),
                         ("escalate", (("--to", True), ("--question", True)))):
        p = sub.add_parser(name, help=f"record a {name} outcome")
        p.add_argument("--proposal", required=True)
        for flag, required in fields:
            if flag == "--entries":
                p.add_argument(flag, nargs="*")
            else:
                p.add_argument(flag, required=required)
        p.add_argument("--now")
        p.set_defaults(fn=cmd_outcome)

    p = sub.add_parser("revoke", help="revoke a decision")
    p.add_argument("--decision-id", required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--now")
    p.set_defaults(fn=cmd_revoke)

    p = sub.add_parser("evaluate", help="judge postings from memory and/or constructed cases")
    p.add_argument("--keys", nargs="*")
    p.add_argument("--cases")
    p.add_argument("--memory", default="memory/memory.json")
    p.set_defaults(fn=cmd_evaluate)

    a = ap.parse_args(argv)
    a.root = Path(a.root).resolve()
    try:
        a.fn(a)
    except gate.Paused as e:
        sys.exit(f"paused: {e}")
