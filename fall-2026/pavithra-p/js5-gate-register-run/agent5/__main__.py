"""python3 -m agent5 <command>

  run [--replay DIR] [--no-claude] [--memory DIR] [--run-id ID]
                         the JS4 agent, unchanged, after the pause check (P4)
  propose RUN [--memory DIR]
                         P5: the run's shortlist becomes a triaged proposal, split into batches of my attention budget
  view FILE              print the screen a reviewer sees for one proposal file
  review FILE            P6: my review, only at a real terminal (/dev/tty)
  release FILE           P7: predicate, independent live check, then the one local file
  revoke DECISION --by NAME --why TEXT
  pause --by NAME --why TEXT | unpause --by NAME
  drill --id ID --stamp original|now
                         P8: write the REPLAY traces for the controlled failure and seed its throwaway memory
  status                 proposals, decisions and release attempts so far
  eval                   P3b: the locked evaluation set through the real filter and triage
  recover FILE --drop KEY --why TEXT
                         P8 recovery: the same batch without one posting, as a new proposal with its own fingerprint
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from agent4 import common, memory, orchestrate, seed

from . import canon, drill, evalset, gate, paths, proposal as prop, release as rel, review as rev


def now():
    return datetime.now(timezone.utc)


def cmd_propose(args):
    run_dir = common.ROOT / args.run if not Path(args.run).is_absolute() else Path(args.run)
    b = prop.build(run_dir, Path(args.memory))
    t = now()
    parent_path, parent_fp = prop.save(b["parent"])
    expired = prop.is_expired(b["parent"], t)
    over = len(b["batches"]) > 1
    parent_outcome = gate.EXPIRED if expired else (f"{gate.DEFERRED}: over my attention budget, split into "
                                                   f"{len(b['batches'])} batches" if over else "see its batch")
    lines = [f"parent {parent_fp[:12]}  {len(b['parent']['items'])} for review, {len(b['excluded'])} left out by triage"
             f"  expires {b['parent']['expires_at']}  ->  {parent_outcome}"]
    paths.append_jsonl(common.ROOT / "proposals" / "index.jsonl",
                       {"at": paths.iso(t), "fingerprint": parent_fp, "kind": "parent", "run": b["parent"]["scope"]["run"],
                        "outcome": parent_outcome})
    for e in b["excluded"]:
        lines.append(f"  triage {e['triage']['outcome'].upper():8} {e['key']}  ({e['triage']['rule']})")
    if expired:
        lines.append("EXPIRED before any review: no batch is offered.")
    else:
        for batch in b["batches"]:
            path, fp = prop.save(batch)
            paths.append_jsonl(common.ROOT / "proposals" / "index.jsonl",
                               {"at": paths.iso(t), "fingerprint": fp, "kind": "batch", "run": batch["scope"]["run"],
                                "batch": batch["scope"]["batch"], "items": [i["key"] for i in batch["items"]]})
            lines.append(f"batch {batch['scope']['batch']}  {fp}  {len(batch['items'])} postings  -> review with:")
            lines.append(f"    python3 -m agent5 review proposals/{fp}.json")
    print("\n".join(lines))
    return 0


def confirm_at_terminal(name, what, tty=None):
    """Added 2026-12-13, after the audit (findings 1 and 10): revoke, pause and unpause, like review, are recorded only
    when the person types their own name at /dev/tty. Claude Code's shell has no terminal, so it cannot do them for me.
    A program given a pseudo-terminal still could; this narrows the gap, it does not close it."""
    tty = tty or rev.open_tty()
    if tty is None:
        print(f"NOT RECORDED: {what} needs a person at a terminal (/dev/tty), and none could be opened")
        return False
    tty.write(f"{what}: type your name ({name}) to confirm: ")
    tty.flush()
    typed = (tty.readline() or "").strip()
    if typed != name:
        tty.write("Not confirmed; nothing recorded.\n")
        tty.flush()
        return False
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m agent5")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--replay")
    r.add_argument("--no-claude", action="store_true")
    r.add_argument("--memory", default=str(common.MEMORY))
    r.add_argument("--run-id")
    p = sub.add_parser("propose")
    p.add_argument("run")
    p.add_argument("--memory", default=str(common.MEMORY))
    for name in ("view", "review", "release"):
        sub.add_parser(name).add_argument("file")
    v = sub.add_parser("revoke")
    v.add_argument("decision")
    v.add_argument("--by", required=True)
    v.add_argument("--why", required=True)
    pa = sub.add_parser("pause")
    pa.add_argument("--by", required=True)
    pa.add_argument("--why", required=True)
    up = sub.add_parser("unpause")
    up.add_argument("--by", required=True)
    d = sub.add_parser("drill")
    d.add_argument("--id", required=True)
    d.add_argument("--stamp", choices=("original", "now"), required=True)
    sub.add_parser("status")
    sub.add_parser("eval")
    rc = sub.add_parser("recover")
    rc.add_argument("file")
    rc.add_argument("--drop", required=True)
    rc.add_argument("--why", required=True)
    args = ap.parse_args(argv)

    if args.cmd == "run":
        if paths.paused():
            print("PAUSED: config/PAUSE exists; the run did not start.")
            return 3
        # relative, so the run's report does not carry this machine's absolute path; watchers resolve it against ROOT
        replay = Path(args.replay) if args.replay else None
        rep = orchestrate.run(run_id=args.run_id, replay=replay, no_claude=args.no_claude, memory_dir=Path(args.memory))
        print(f"run {rep['run']}: {rep.get('status')}; report in runs/{rep['run']}/report.md")
        return 0 if str(rep.get("status", "")).startswith("finished") else 1
    if args.cmd == "propose":
        return cmd_propose(args)
    if args.cmd == "view":
        obj, fp, ok = prop.load(args.file)
        print(prop.view(obj, fp) + ("" if ok else "\nWARNING: not canonical"))
        return 0
    if args.cmd == "review":
        try:
            return 0 if rev.review(args.file) else 1
        except rev.NoTerminal as e:
            print(f"NOT RECORDED: {e}")
            return 4
    if args.cmd == "release":
        out = rel.release(args.file, now(), clock=now)
        print(json.dumps(out, indent=1, sort_keys=True))
        return 0 if out["outcome"] == "RELEASED" else 1
    if args.cmd == "revoke":
        approvers = gate.load_approvers()
        if not gate.may(approvers, args.by, "revoke"):
            print(f"REFUSED: {args.by!r} may not revoke")
            return 1
        if not confirm_at_terminal(args.by, f"revoke {args.decision}"):
            return 4
        paths.append_jsonl(paths.APPROVALS / "revocations.jsonl",
                           {"decision_id": args.decision, "by": args.by, "why": args.why, "at": paths.iso(now())})
        print(f"revoked {args.decision}")
        return 0
    if args.cmd in ("pause", "unpause"):
        approvers = gate.load_approvers()
        if not gate.may(approvers, args.by, "pause"):
            print(f"REFUSED: {args.by!r} may not pause or unpause")
            return 1
        if not confirm_at_terminal(args.by, args.cmd):
            return 4
        if args.cmd == "pause":
            paths.PAUSE.write_text(f"paused by {args.by} at {paths.iso(now())}: {args.why}\n", encoding="utf-8")
        elif paths.PAUSE.exists():
            paths.PAUSE.unlink()
        paths.append_jsonl(paths.APPROVALS / "pauses.jsonl", {"cmd": args.cmd, "by": args.by, "at": paths.iso(now()),
                                                              "why": getattr(args, "why", "")})
        print(f"{args.cmd}d by {args.by}")
        return 0
    if args.cmd == "drill":
        before = drill.live_memory_digest()
        replay, made = drill.make(args.id, args.stamp)
        mdir = drill.memory_dir(args.id)
        if not memory.versions(mdir):
            path, digest, _ = seed.run(memory_dir=mdir)
            made["seeded_memory"] = {"path": str(Path(path).relative_to(common.ROOT)), "sha256": digest}
        made["live_memory_before"] = before
        paths.write_bytes(common.ROOT / "drills" / args.id / "drill.json",
                          json.dumps(made, indent=1, sort_keys=True).encode("utf-8"))
        print(json.dumps(made, indent=1, sort_keys=True))
        print(f"\nnext: python3 -m agent5 run --replay {replay.relative_to(common.ROOT)} --no-claude "
              f"--memory {mdir.relative_to(common.ROOT)} --run-id <id>")
        return 0
    if args.cmd == "status":
        for name in ("proposals/index.jsonl", "approvals/decisions.jsonl", "approvals/releases.jsonl"):
            print(f"== {name}")
            for row in paths.read_jsonl(common.ROOT / name):
                print("  " + json.dumps({k: row[k] for k in row if k not in ("scope", "items")} if "scope" in row else row,
                                        sort_keys=True)[:240])
        return 0
    if args.cmd == "recover":
        obj, fp, ok = prop.load(args.file)
        if not ok or obj.get("kind") != "batch":
            print("REFUSED: recover takes a canonical batch proposal")
            return 1
        new, dropped = prop.without(obj, args.drop)
        if not dropped:
            print(f"REFUSED: {args.drop} is not in this batch")
            return 1
        path, new_fp = prop.save(new)
        paths.append_jsonl(common.ROOT / "proposals" / "index.jsonl",
                           {"at": paths.iso(now()), "fingerprint": new_fp, "kind": "recovery", "from": fp,
                            "dropped": args.drop, "why": args.why, "items": [i["key"] for i in new["items"]]})
        print(f"recovery {new_fp}  from {fp[:12]}, without {args.drop}\n    python3 -m agent5 review proposals/{new_fp}.json")
        return 0
    if args.cmd == "eval":
        cases_sha = common.sha256_file(evalset.CASES)
        rows = evalset.run()
        s = evalset.summary(rows)
        at = paths.iso(now())
        out = common.ROOT / "evalset"
        paths.write_bytes(out / "results.json", json.dumps({"ran_at": at, "cases_sha256": cases_sha, "summary": s,
                                                            "rows": rows}, indent=1, sort_keys=True).encode("utf-8"))
        paths.write_bytes(out / "results.md", evalset.markdown(rows, s, at, cases_sha).encode("utf-8"))
        print(json.dumps(s, indent=1))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
