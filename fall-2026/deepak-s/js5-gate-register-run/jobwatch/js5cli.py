"""JS5 commands (APPROVAL.md, CONTROLLED_FAILURE.md). Each reads and writes through jobwatch/tools.py.

    propose  --run R [--budget 5]                      -> proposals/<R>-v1.json (prints the fingerprint)
    lookup   --proposal P                              -> proposals/<id>/lookups-<ts>.json, bodies beside it
    approve  --proposal P --approver NAME --verdict V --reason-file F [--at TS]
                                                       -> appends to approvals/approvals.json (compare-and-swap)
    revoke   --proposal P --by NAME --reason TEXT      -> appends a revocation
    gate     --proposal P (--lookups L | --fresh) [--after-approval] [--now TS] [--out NAME]
                                                       -> proposals/<id>/gate-<name>.json; exit 0/8/9/10
    evaluate --set evalset/evalset.json --out NAME     -> evaluation/NAME.json and .md

Exit codes: 0 APPROVE or done, 1 error, 5 PAUSED (config/PAUSE exists; nothing fetched),
8 REFUSE, 9 DEFER, 10 ESCALATE.

Written by Claude Code (claude-opus-5-5), 2026-12-13.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

from jobwatch import evaluation, gate

JS5_COMMANDS = ("propose", "lookup", "approve", "revoke", "gate", "evaluate")
EXIT_OK, EXIT_ERROR, EXIT_PAUSED = 0, 1, 5
EXIT_FOR = {gate.APPROVE: 0, gate.REFUSE: 8, gate.DEFER: 9, gate.ESCALATE: 10}


def _utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _stamp(ts):
    return ts.replace("-", "").replace(":", "")


def _json(tools, path):
    return json.loads(tools.read_file(path))


def _write(tools, path, doc):
    tools.write_file(path, (json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8"))


def _boards(tools):
    return {f"{b['system']}:{b['slug']}": b for b in _json(tools, "config/boards.json")["boards"]}


def _pid(proposal_path):
    return os.path.splitext(os.path.basename(proposal_path))[0]


def build_parser():
    p = argparse.ArgumentParser(prog="python -m jobwatch")
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("propose")
    a.add_argument("--run", required=True)
    a.add_argument("--budget", type=int, default=gate.ATTENTION_BUDGET)
    a = sub.add_parser("lookup")
    a.add_argument("--proposal", required=True)
    a = sub.add_parser("approve")
    a.add_argument("--proposal", required=True)
    a.add_argument("--approver", required=True)
    a.add_argument("--verdict", required=True, choices=gate.VERDICTS)
    a.add_argument("--reason-file", required=True)
    a.add_argument("--at")
    a = sub.add_parser("revoke")
    a.add_argument("--proposal", required=True)
    a.add_argument("--by", required=True)
    a.add_argument("--reason", required=True)
    a = sub.add_parser("gate")
    a.add_argument("--proposal", required=True)
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--lookups")
    g.add_argument("--fresh", action="store_true")
    a.add_argument("--after-approval", action="store_true")
    a.add_argument("--now")
    a.add_argument("--out")
    a = sub.add_parser("evaluate")
    a.add_argument("--set", required=True, dest="evalset")
    a.add_argument("--out", required=True)
    return p


def cmd_propose(args, tools):
    from jobwatch import filter as F

    R = args.run.rstrip("/").split("/")[-1]
    summary = _json(tools, f"runs/{R}/summary.json")
    data = {d["key"]: d for d in map(json.loads, tools.read_file(f"data/postings-{R}.jsonl").decode("utf-8").splitlines())}
    outs = [json.loads(x) for x in tools.read_file(f"data/filter-v1-{R}.jsonl").decode("utf-8").splitlines()]
    kept = F.rank([o for o in outs if o.get("decision") == "keep"])
    raw_sha = {}
    items = []
    for o in kept:
        d = data[o["key"]]
        if d["raw_file"] not in raw_sha:
            raw_sha[d["raw_file"]] = hashlib.sha256(tools.read_file(d["raw_file"])).hexdigest()
        items.append(gate.make_item(d["key"], d["title"], d["location"], d["url"], o["score"], R, raw_sha[d["raw_file"]],
                                    filter_version=o["version"], auth_quote=gate.authorization_quote(d.get("text"))))
    scope = {"boards": sorted(_boards(tools)), "collection_date": summary["started_at"][:10], "source_run": R}
    p = gate.build_proposal(items, scope, summary["started_at"], gate.expiry_for(summary["started_at"]),
                            proposal_id=f"{R}-v1", budget=args.budget)
    path = f"proposals/{p['proposal_id']}.json"
    _write(tools, path, p)
    print(f"jobwatch: proposal {path}: {len(p['items'])} items, {len(p['deferred_overflow'])} deferred over budget "
          f"{args.budget}; expires {p['expires_at']}; fingerprint {p['fingerprint']}")
    return EXIT_OK


def do_lookups(tools, proposal, pid, at=None):
    boards = _boards(tools)
    at = at or _utc()
    recs = {}
    for it in proposal["items"]:
        rec, body = gate.lookup_item(tools, it, boards, at)
        safe = it["key"].replace(":", "_")
        if body:
            bpath = f"proposals/{pid}/lookup-bodies/{safe}-{_stamp(at)}.body"
            tools.write_file(bpath, body)
            rec["body_file"] = bpath
        recs[it["key"]] = rec
    out = f"proposals/{pid}/lookups-{_stamp(at)}.json"
    _write(tools, out, {"proposal_id": pid, "fingerprint": gate.fingerprint(proposal), "at": at, "lookups": recs})
    return out, recs


def cmd_lookup(args, tools):
    proposal = _json(tools, args.proposal)
    out, recs = do_lookups(tools, proposal, _pid(args.proposal))
    summary = ", ".join(f"{k}: {r['status'] if r['status'] is not None else r['error']}" for k, r in recs.items())
    print(f"jobwatch: lookups {out}: {summary}")
    return EXIT_OK


def _approvals_doc(tools):
    try:
        return gate.load_approvals(tools)
    except gate.js4cas.NotVersioned:
        gate.init_approvals(tools)
        return gate.load_approvals(tools)


def cmd_approve(args, tools):
    proposal = _json(tools, args.proposal)
    reason = tools.read_file(args.reason_file).decode("utf-8").strip()
    rec = gate.approval_record(proposal, args.approver, args.at or _utc(), args.verdict, reason)
    doc = _approvals_doc(tools)
    r = gate.append_record(tools, "records", rec, expected=doc["version"])
    print(f"jobwatch: approval record {args.verdict} by {args.approver!r} for {rec['fingerprint']} "
          f"(approvals v{r['version_before']} -> v{r['version_after']})")
    return EXIT_OK


def cmd_revoke(args, tools):
    proposal = _json(tools, args.proposal)
    rec = gate.revocation_record(gate.fingerprint(proposal), args.by, _utc(), args.reason)
    doc = _approvals_doc(tools)
    r = gate.append_record(tools, "revocations", rec, expected=doc["version"])
    print(f"jobwatch: revocation of {rec['fingerprint']} (approvals v{r['version_before']} -> v{r['version_after']})")
    return EXIT_OK


def next_run_after(tools, source_run):
    """The start time of the earliest collection run newer than the proposal's source run, or None."""
    newer = sorted(d for d in os.listdir("runs") if d > source_run and os.path.isdir(os.path.join("runs", d)))
    for d in newer:
        try:
            return _json(tools, f"runs/{d}/summary.json")["started_at"]
        except FileNotFoundError:
            continue
    return None


def cmd_gate(args, tools):
    proposal = _json(tools, args.proposal)
    pid = _pid(args.proposal)
    if args.fresh:
        lk_path, lookups = do_lookups(tools, proposal, pid, at=args.now)  # one clock for the lookups and the gate
    else:
        lk_path, lookups = args.lookups, _json(tools, args.lookups)["lookups"]
    doc = _approvals_doc(tools)
    now = args.now or _utc()
    v = gate.decide(proposal, doc["records"], lookups, now, gate.read_approvers(tools),
                    budget=proposal.get("attention_budget", gate.ATTENTION_BUDGET),
                    revocations=doc["revocations"],
                    next_run_started_at=next_run_after(tools, proposal["scope"].get("source_run", "")),
                    after_approval=args.after_approval)
    out = f"proposals/{pid}/gate-{args.out or _stamp(now)}.json"
    _write(tools, out, {"proposal": args.proposal, "lookups": lk_path, "now": now, "approvals_version": doc["version"],
                        "after_approval": args.after_approval, **v.to_json()})
    print(f"jobwatch: gate {v.verdict} ({out}); approved {len(v.approved_keys)}, deferred {v.deferred_count}")
    for r in v.reasons:
        print(f"  reason: {r}")
    return EXIT_FOR[v.verdict]


def cmd_evaluate(args, tools):
    es = _json(tools, args.evalset)
    def save_body(key, at, body):
        path = f"evaluation/{args.out}/lookup-bodies/{key.replace(':', '_')}-{_stamp(at)}.body"
        tools.write_file(path, body)
        return path

    res = evaluation.run(tools, es, _boards(tools), save_body=save_body)
    res["evalset"] = args.evalset
    _write(tools, f"evaluation/{args.out}.json", res)
    tools.write_file(f"evaluation/{args.out}.md", evaluation.to_markdown(res, f"Evaluation {args.out}").encode("utf-8"))
    print(f"jobwatch: evaluation/{args.out}.json: skipped {res['skipped']} of {res['evaluated']} (skip rate {res['skip_rate']})")
    return EXIT_OK


def main(argv, transport=None):
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else EXIT_ERROR
    if args.command in ("lookup", "gate", "evaluate") and gate.paused():
        print(f"jobwatch: PAUSED: {gate.PAUSE_FILE} exists; nothing fetched", file=sys.stderr)
        return EXIT_PAUSED
    tools = gate.gate_tools(transport=transport)
    try:
        return globals()[f"cmd_{args.command}"](args, tools)
    except gate.js4cas.StaleWrite as e:
        print(f"jobwatch: {e}", file=sys.stderr)
        return 6
    except Exception as e:
        print(f"jobwatch: {args.command} failed: {type(e).__name__}: {e}", file=sys.stderr)
        return EXIT_ERROR
