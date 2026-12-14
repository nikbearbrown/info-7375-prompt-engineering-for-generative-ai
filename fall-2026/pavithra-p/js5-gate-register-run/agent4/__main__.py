"""python3 -m agent4 <command>

  seed                         I0, once: Day 0 (SEEDED) into memory version 1
  plancheck [--plan FILE]      S0 on its own; prints the checks and pass or fail
  run [--replay RUN] [--no-claude] [--memory DIR]
                               one full run: S0, O, both watchers, S9 to S11
  watcher --name A|B --run ID  one watcher (O starts these; also used by the premortem trigger)
  diff A B                     the memory diff between versions A and B
"""
import argparse
import json
import sys
import time
from pathlib import Path

from . import common, diff, memory, orchestrate, plancheck, seed, watcher


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m agent4")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seed")
    p = sub.add_parser("plancheck")
    p.add_argument("--plan", default=str(common.ROOT / "plan.json"))
    p.add_argument("--memory", default=str(common.MEMORY))
    r = sub.add_parser("run")
    r.add_argument("--run-id")
    r.add_argument("--replay", help="runs/<id> of a saved run: read its board lists instead of the network (REPLAY)")
    r.add_argument("--no-claude", action="store_true")
    r.add_argument("--memory", default=str(common.MEMORY))
    w = sub.add_parser("watcher")
    w.add_argument("--name", required=True)
    w.add_argument("--run", required=True)
    w.add_argument("--memory", default=str(common.MEMORY))
    w.add_argument("--replay")
    w.add_argument("--no-claude", action="store_true")
    w.add_argument("--pause-before-link", type=float, default=0,
                   help="test only (the premortem): pause this many seconds between the temporary file and its version name")
    d = sub.add_parser("diff")
    d.add_argument("a", type=int)
    d.add_argument("b", type=int)
    d.add_argument("--memory", default=str(common.MEMORY))
    args = ap.parse_args(argv)

    if args.cmd == "seed":
        path, digest, state = seed.run()
        print(f"I0 (SEEDED): wrote {path.relative_to(common.ROOT)} sha256 {digest}; "
              f"{len(state['postings'])} postings from {sum(b['last_result'] == 'checked' for b in state['boards'].values())} boards")
        return 0
    if args.cmd == "plancheck":
        ok, lines = plancheck.check(plancheck.load(args.plan), memory_dir=Path(args.memory))
        print("\n".join(lines))
        return 0 if ok else 1
    if args.cmd == "run":
        replay = (common.ROOT / args.replay) if args.replay else None
        rep = orchestrate.run(run_id=args.run_id, replay=replay, no_claude=args.no_claude, memory_dir=Path(args.memory))
        print(f"run {rep['run']}: {rep.get('status')}; report in runs/{rep['run']}/report.md")
        return 0 if rep.get("status", "").startswith("finished") else 1
    if args.cmd == "watcher":
        boards = common.load_config("watchers")[args.name]
        run_dir = common.RUNS / args.run
        pol = common.policy()
        hooks = {}
        if args.pause_before_link:
            def pause(tmp, seconds=args.pause_before_link):
                pol.write_text(run_dir / f"paused-{args.name}.txt", f"{common.now_iso()} paused before link; temporary file {Path(tmp).name}\n")
                time.sleep(seconds)
            hooks["before_link"] = pause
        wt = watcher.Watcher(args.name, boards, args.run, run_dir, memory_dir=Path(args.memory), pol=pol,
                             replay_dir=(common.ROOT / args.replay) if args.replay else None, no_claude=args.no_claude, hooks=hooks)
        info = wt.run()
        print(json.dumps({k: info.get(k) for k in ("watcher", "status", "version_read", "version_written", "reason")}))
        return 0 if info.get("status") == "committed" else 1
    if args.cmd == "diff":
        out, d = diff.run(args.a, args.b, memory_dir=Path(args.memory))
        print(f"{out.relative_to(common.ROOT)}: {len(d['added'])} new, {len(d['changed'])} status changes")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
