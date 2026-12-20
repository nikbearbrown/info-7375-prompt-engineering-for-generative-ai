"""JS5 commands. Run from js5-gate-register-run/:

    SSL_CERT_FILE=$(python3 -m certifi) python3 -m js5.cli fetch --label live       # 4 public GETs (live)
    python3 -m js5.cli propose --run <run_id>                    # evaluate, freeze the proposal, write the review sheet
    SSL_CERT_FILE=$(python3 -m certifi) python3 -m js5.cli recheck --run <run_id> --live
    python3 -m js5.cli recheck --run <run_id> --saved <dir>      # offline re-check from saved bodies
    python3 -m js5.cli apply --run <run_id> --decision <file> --recheck <file>   # the gate; the only write
    python3 -m js5.cli revoke --decision-id <id> --by "Riya Kapadnis" --why "..."
    python3 -m js5.cli eval                                      # the eval set against Riya's locked labels
"""

import argparse
import collections
import gzip
import hashlib
import json
import sys
from pathlib import Path

from . import agent, boards, gate, paths, recheck as RC, sheet

RUNS = paths.ROOT / "runs"
STATE = paths.ROOT / "state"


def _dump(obj, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


def _rel(p):
    try:
        return str(Path(p).resolve().relative_to(paths.ROOT.resolve()))
    except ValueError:
        return str(p)


def cmd_fetch(a):
    from js4.run import live_get
    now = RC.utcnow()
    run_id = now.strftime("%Y%m%dT%H%M%SZ") + f"-{a.label}"
    raw = RUNS / run_id / "raw"
    log = {"run_id": run_id, "kind": "live", "started_at": gate.iso(now), "boards": {}}
    for system, board in boards.load_boards():
        body, url = boards.fetch_live(system, board, RUNS / run_id, live_get)
        p = raw / f"{system}-{board}.json.gz"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(gzip.compress(body))
        log["boards"][f"{system}:{board}"] = {"url": url, "postings": len(boards.parse(system, board, body)),
                                              "body_sha256": hashlib.sha256(body).hexdigest()}
    log["finished_at"] = gate.iso(RC.utcnow())
    _dump(log, RUNS / run_id / "fetch.json")
    print(json.dumps(log, indent=1))
    print(f"\nrun_id: {run_id}")


def evaluate_run(run_dir):
    flt = agent.load_filter()
    evaluated, postings = [], {}
    for system, board in boards.load_boards():
        for p in boards.parse(system, board, boards.read_saved(run_dir / "raw", system, board)):
            evaluated.append(agent.evaluate(p, "listed", flt))
            postings[f"{p['board']}|{p['id']}"] = p
    return evaluated, postings


def cmd_propose(a):
    run_dir = RUNS / a.run
    if (run_dir / "proposal.json").exists():
        sys.exit("REFUSED: proposal.json exists; a frozen proposal is never rewritten (make a new run)")
    fetch = json.loads((run_dir / "fetch.json").read_text())
    evaluated, postings = evaluate_run(run_dir)
    with gzip.open(run_dir / "evaluated.jsonl.gz", "wt") as f:
        for r in evaluated:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    kept = [r for r in evaluated if r["outcome"] == "keep"]
    held = [r for r in evaluated if r["outcome"] == "escalate"]
    scope = {"boards": sorted(fetch["boards"]), "date": fetch["started_at"][:10],
             "filter": "v1.1", "filter_sha256": agent.filter_sha256()}
    now = RC.utcnow()
    proposal = gate.make_proposal(a.run, scope, kept, held, now)
    fp = gate.fingerprint(proposal)
    _dump(proposal, run_dir / "proposal.json")
    (run_dir / "proposal.fingerprint").write_text(fp + "\n")
    counts = collections.Counter(r["outcome"] for r in evaluated)
    n = len(evaluated)
    summary = {"run_id": a.run, "evaluated": n, "outcomes": dict(counts),
               "skip_rate": round(counts["skip"] / n, 4) if n else None,
               "skip_reasons_top": collections.Counter(
                   (r["reason"] or "").split(" ")[0] for r in evaluated if r["outcome"] == "skip").most_common(),
               "reviewed": len(proposal["items"]), "deferred_over_budget": len(proposal["deferred"]),
               "held_for_ogs": len(proposal["held_for_ogs"]), "fingerprint": fp,
               "created_at": proposal["created_at"], "expires_at": proposal["expires_at"]}
    _dump(summary, run_dir / "summary.json")
    (run_dir / "review-sheet.html").write_text(sheet.build(proposal, evaluated, postings))
    print(json.dumps(summary, indent=1))


def cmd_sheet(a):
    """Rebuild ONLY the review page for a frozen proposal (FINDINGS F6). The proposal and fingerprint are untouched."""
    run_dir = RUNS / a.run
    proposal = json.loads((run_dir / "proposal.json").read_text())
    with gzip.open(run_dir / "evaluated.jsonl.gz", "rt") as f:
        evaluated = [json.loads(x) for x in f]
    _, postings = evaluate_run(run_dir)
    (run_dir / "review-sheet.html").write_text(sheet.build(proposal, evaluated, postings))
    print(f"rebuilt review-sheet.html for {a.run}, fingerprint {gate.fingerprint(proposal)}")


def cmd_recheck(a):
    run_dir = RUNS / a.run
    proposal = json.loads((run_dir / "proposal.json").read_text())
    now = RC.utcnow()
    if a.live:
        from js4.run import live_get
        stamp = now.strftime("%Y%m%dT%H%M%SZ")
        res = RC.recheck(proposal, now, live_get=live_get, save_dir=run_dir / f"recheck-{stamp}-raw")
    else:
        res = RC.recheck(proposal, now, raw_dir=Path(a.saved))
        stamp = now.strftime("%Y%m%dT%H%M%SZ") + "-saved"
    out = run_dir / f"recheck-{stamp}.json"
    _dump(res, out)
    print(json.dumps({k: res[k] for k in ("checked_at", "mode")}, indent=1))
    for k, v in res["items"].items():
        print(f"  {v['status']:<11} {(v['content_sha256'] or '-')[:12]}  {k}")
    print(f"\nwritten: {_rel(out)}")


def _revoked():
    p = STATE / "revocations.json"
    return [r["decision_id"] for r in json.loads(p.read_text())] if p.exists() else []


def cmd_apply(a):
    run_dir = RUNS / a.run
    proposal = json.loads((run_dir / "proposal.json").read_text())
    decision = json.loads(Path(a.decision).read_text())
    rc = json.loads(Path(a.recheck).read_text())
    res = gate.apply_decision(proposal, decision, rc, RC.utcnow(), STATE, _revoked())
    res["decision_file"], res["recheck_file"] = str(a.decision), str(a.recheck)
    log = STATE / "gate-log.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a") as f:
        f.write(json.dumps(res, ensure_ascii=False) + "\n")
    print(json.dumps(res, indent=1))
    sys.exit(0 if res["outcome"] == "approve" else 2)


def cmd_revoke(a):
    p = STATE / "revocations.json"
    cur = json.loads(p.read_text()) if p.exists() else []
    cur.append({"decision_id": a.decision_id, "by": a.by, "why": a.why, "at": gate.iso(RC.utcnow())})
    _dump(cur, p)
    print(f"revoked {a.decision_id}")


def cmd_eval(a):
    from . import evalset
    evalset.main()


def main(argv=None):
    ap = argparse.ArgumentParser(description="JS5: the gate, the register, and the supervised run")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--label", default="live")
    p = sub.add_parser("propose")
    p.add_argument("--run", required=True)
    sh = sub.add_parser("sheet")
    sh.add_argument("--run", required=True)
    r = sub.add_parser("recheck")
    r.add_argument("--run", required=True)
    g = r.add_mutually_exclusive_group(required=True)
    g.add_argument("--live", action="store_true")
    g.add_argument("--saved")
    ap_ = sub.add_parser("apply")
    ap_.add_argument("--run", required=True)
    ap_.add_argument("--decision", required=True)
    ap_.add_argument("--recheck", required=True)
    v = sub.add_parser("revoke")
    v.add_argument("--decision-id", required=True)
    v.add_argument("--by", required=True)
    v.add_argument("--why", required=True)
    sub.add_parser("eval")
    a = ap.parse_args(argv)
    {"fetch": cmd_fetch, "propose": cmd_propose, "sheet": cmd_sheet, "recheck": cmd_recheck, "apply": cmd_apply,
     "revoke": cmd_revoke, "eval": cmd_eval}[a.cmd](a)


if __name__ == "__main__":
    main()
