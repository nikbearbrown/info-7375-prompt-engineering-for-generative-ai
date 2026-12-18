"""python -m agent5 propose | review | approve | apply | run | refuse | defer | escalate | revoke | evaluate

Offline by default: every command reads saved files and writes only under approved/ (or prints). Two
exceptions send GET requests, and only when asked: run --live, and apply --live (the re-check of every
approved posting, CONTRACT-FINAL.md item 1). apply --recheck-replay <manifest> serves the re-check from
saved responses instead; apply with neither refuses.
Times default to the current UTC time read here, at the command, and are passed into the gate.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from agent5 import attention, evaluate, gate, proposal as proposal_mod
from agent5 import recheck as recheck_mod
from agent5 import run as run_mod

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
    run_dir = Path(a.root) / "runs" / a.run_id
    run = proposal_mod.run_info(run_dir)
    p = proposal_mod.build(_load(Path(a.root) / a.memory), run, _now(a.created_at),
                           refusals=gate.read_outcomes(a.root), texts=proposal_mod.texts_from_run(run_dir))
    fp = gate.fingerprint(p)
    out = gate.approved_dir(a.root) / "proposals" / f"{a.run_id}-{fp[:12]}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(p, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    _print({"proposal": str(out.relative_to(a.root)), "entries": len(p["entries"]), "fingerprint": fp,
            "expires_at": p["expires_at"], "excluded": [e["key"] for e in p["excluded"]],
            "escalations": [{"key": s["key"], "to": s["escalate"]["to"], "question": s["escalate"]["question"],
                             "wording": s["wording"]} for s in p["authorization"]["skipped"]],
            "authorization_not_checked": p["authorization"]["not_checked"]})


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


# --- approve (record only) and apply (the effect boundary) ------------------------------------------
def cmd_approve(a):
    """Record my decision against the batch as I reviewed it: approved/decisions/<id>.json, bound to the
    batch fingerprint I was shown and the prefix I typed. Writes no approved/<id>.md; apply does that."""
    try:
        rec, decision = gate.record_approval(a.root, _load(a.proposal), a.proposal, a.decision_id, a.approver,
                                             a.typed_prefix, a.budget, _now(a.now))
    except ValueError as e:
        sys.exit(f"not recorded: {e}")
    except FileExistsError:
        sys.exit(f"not recorded: a decision {a.decision_id!r} is already recorded")
    _print({"outcome": "decision recorded (nothing applied yet)", "decision": str(rec.relative_to(a.root)),
            "fingerprint": decision["fingerprint"], "batch_keys": decision["batch_keys"]})


def cmd_apply(a):
    """At the effect boundary: rebuild the batch from CURRENT memory, the decision's run and the CURRENT
    refusals in outcomes.jsonl (so a key refused after approval voids it), then let the gate write
    approved/<id>.md or refuse with its reasons. Every attempt, approved or refused, is appended to
    approved/outcomes.jsonl as one "apply" record (gate.log_apply).

    CONTRACT-FINAL.md item 1 (2026-12-17): only when the gate's conditions hold, every posting in the batch
    is re-checked live (agent5.recheck); any gone, changed or unverified posting refuses the apply with
    "The approved batch is no longer valid. Require a fresh review and approval." The gate runs first, so a
    gate refusal sends no request. Without --live or --recheck-replay, apply refuses (recheck_required)."""
    now = _now(a.now)
    # Final audit A5 (2026-12-18): a re-check served from a replay manifest is SIMULATED, and every record,
    # printed result and shortlist of that apply says so. A live re-check is not labelled.
    mode = "live" if a.live else ("replay" if a.recheck_replay else None)
    sim = dict(simulated=mode == "replay", recheck_mode=mode)
    if not gate.safe_id(a.decision):
        gate.log_apply(a.root, now, a.decision, "refused", ["decision_id"], **sim)
        sys.exit(f"refused: decision {a.decision!r} is not a safe file name")
    rec = gate.approved_dir(a.root) / "decisions" / f"{a.decision}.json"
    if not rec.is_file():
        gate.log_apply(a.root, now, a.decision, "refused", ["no_decision"], **sim)
        sys.exit(f"refused: no recorded decision {a.decision!r} (run approve first)")
    decision = _load(rec)
    run_dir = Path(a.root) / "runs" / decision["run_id"]
    run = proposal_mod.run_info(run_dir)
    fresh = attention.batch(
        proposal_mod.build(_load(Path(a.root) / a.memory), run, datetime.fromisoformat(decision["created_at"]),
                           refusals=gate.read_outcomes(a.root), texts=proposal_mod.texts_from_run(run_dir)),
        decision["budget"])
    log = dict(fresh_fingerprint=gate.fingerprint(fresh), recorded_fingerprint=decision.get("fingerprint"),
               proposal_fingerprint=decision.get("proposal_fingerprint"),
               fresh_batch_keys=[x["key"] for x in fresh["entries"]], approver=decision.get("approver"), **sim)
    reasons = gate.check(fresh, decision, now, a.root)
    if not reasons and not (a.live or a.recheck_replay):
        gate.log_apply(a.root, now, a.decision, "refused", ["recheck_required"], **log)
        sys.exit("refused: apply re-checks every approved posting live first; pass --live "
                 "(or --recheck-replay <manifest> to serve the re-check from saved responses)")
    if not reasons:
        import time
        if a.live:
            from agent4.http import live_get as get
        else:
            from agent4.http import ReplayClient
            get = ReplayClient(a.recheck_replay)
        r = recheck_mod.recheck(a.root, fresh, Path(a.root) / "runs" / decision["run_id"], get, time.monotonic)
        log["recheck"] = r
        if not r["ok"]:
            gate.log_apply(a.root, now, a.decision, "refused", r["reasons"], **log)
            _print({"outcome": "refused by the live re-check", **sim, "message": r["message"], "reasons": r["reasons"],
                    "entries": [{k: x.get(k) for k in ("key", "result", "http_status", "changed", "detail")}
                                for x in r["entries"] if x["result"] != "same"],
                    "decision": str(rec.relative_to(a.root)), "at": now.isoformat(),
                    "logged": "approved/outcomes.jsonl"})
            sys.exit(1)
    try:
        path = gate.write_approved(a.root, fresh, decision, now, a.recheck_replay)
    except gate.GateRefused as e:
        gate.log_apply(a.root, now, a.decision, "refused", e.reasons, **log)
        _print({"outcome": "refused by the gate", **sim, "reasons": e.reasons, "decision": str(rec.relative_to(a.root)),
                "fresh_fingerprint": log["fresh_fingerprint"], "recorded_fingerprint": log["recorded_fingerprint"],
                "fresh_batch_keys": log["fresh_batch_keys"], "at": now.isoformat(), "logged": "approved/outcomes.jsonl"})
        sys.exit(1)
    gate.log_apply(a.root, now, a.decision, "approved", [], **log)
    _print({"outcome": "approved", **sim, "file": str(Path(path).relative_to(a.root)),
            "fingerprint": decision["fingerprint"], "at": now.isoformat(), "logged": "approved/outcomes.jsonl"})


def cmd_review_page(a):
    """CONTRACT-FINAL.md item 3: the local review page (agent5.review_page), 127.0.0.1 only."""
    from agent5 import review_page
    review_page.serve(a.root, a.proposal, a.budget, a.port)


# --- refuse / defer / escalate / revoke ------------------------------------------------------------
def cmd_outcome(a):
    """refuse / defer / escalate, recorded with who decided (--by, only "Nishant U") and both fingerprints.
    defer's "by when" date is --by-date; it is stored as the record's "by" field."""
    names = {"reason": "reason", "entries": "entries", "condition": "condition", "checker": "checker",
             "by_date": "by", "to": "to", "question": "question"}
    details = {field: getattr(a, arg) for arg, field in names.items() if getattr(a, arg, None)}
    try:
        _print(gate.record(a.root, a.cmd, _load(a.proposal), _now(a.now), decided_by=a.by, **details))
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


# --- run ----------------------------------------------------------------------------------------
def cmd_run(a):
    """A live JS4 run (JS4 budgets from config/budgets.json and PLAN.md, memory/memory.json), through
    agent5.run.run, which checks PAUSE before any request. Replays stay with python -m agent4."""
    if not a.live:
        sys.exit("refused: only --live is supported here; use python -m agent4 run --replay for replays")
    gate.require_not_paused(a.root)
    import time
    from agent4.http import live_get
    report = run_mod.run(a.root, a.run_id, live_get, time.monotonic, label=a.label, mode="live")
    _print({k: report.get(k) for k in ("run_id", "label", "exit", "failed_edge", "step_reached", "withheld")}
           | {"memory": {k: (report.get("memory") or {}).get(k) for k in ("before", "after")}})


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

    p = sub.add_parser("review-page", help="serve the local review page for a proposal (127.0.0.1 only)")
    p.add_argument("--proposal", required=True)
    p.add_argument("--budget", type=int, default=attention.BUDGET)
    p.add_argument("--port", type=int, default=0, help="0 picks a free port")
    p.set_defaults(fn=cmd_review_page)

    p = sub.add_parser("approve", help="record my decision on the reviewed batch (writes no shortlist)")
    p.add_argument("--proposal", required=True)
    p.add_argument("--decision-id", required=True)
    p.add_argument("--approver", required=True)
    p.add_argument("--typed-prefix", required=True)
    p.add_argument("--budget", type=int, default=attention.BUDGET)
    p.add_argument("--now")
    p.set_defaults(fn=cmd_approve)

    p = sub.add_parser("apply", help="run the gate at the effect boundary for a recorded decision")
    p.add_argument("--decision", required=True)
    p.add_argument("--memory", default="memory/memory.json")
    p.add_argument("--now")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--live", action="store_true", help="re-check every approved posting with live GET requests")
    g.add_argument("--recheck-replay", help="serve the re-check from a saved-response manifest (tests, demos)")
    p.set_defaults(fn=cmd_apply)

    for name, fields in (("refuse", (("--reason", True), ("--entries", False))),
                         ("defer", (("--condition", True), ("--checker", True), ("--by-date", True), ("--entries", False))),
                         ("escalate", (("--to", True), ("--question", True)))):
        p = sub.add_parser(name, help=f"record a {name} outcome")
        p.add_argument("--proposal", required=True)
        for flag, required in fields:
            if flag == "--entries":
                p.add_argument(flag, nargs="*")
            else:
                p.add_argument(flag, required=required)
        p.add_argument("--by", required=True, help='who decided: only "Nishant U" is accepted')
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

    p = sub.add_parser("run", help="a live JS4 run behind the PAUSE check")
    p.add_argument("--live", action="store_true")
    p.add_argument("--run-id", required=True)
    p.add_argument("--label", required=True)
    p.set_defaults(fn=cmd_run)

    a = ap.parse_args(argv)
    a.root = Path(a.root).resolve()
    try:
        a.fn(a)
    except gate.Paused as e:
        sys.exit(f"paused: {e}")
