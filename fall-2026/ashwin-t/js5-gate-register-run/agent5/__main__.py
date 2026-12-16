"""Command line. Run every command from the JS5 folder.

  python3 -m agent5 run                       S1-S6, LIVE (two GETs to boards-api.greenhouse.io, plus rechecks)
  python3 -m agent5 approve RUN_ID --student "NAME" --statement "TEXT"   (JS4's S7a, kept until the JS5 gate)
  python3 -m agent5 commit RUN_ID             S7b
  python3 -m agent5 planted-demo RUN_ID [--label L]  PLANTED errors on copies of a real run's report/claims (offline)
  python3 -m agent5 gate show RUN_ID          JS5 gate (APPROVAL.md): build, fingerprint and show the proposal
  python3 -m agent5 gate approve RUN_ID       interactive only: type it yourself at a terminal (refuses otherwise)
  python3 -m agent5 gate release RUN_ID       LIVE per-job recheck of approved postings, then release (G1)
  python3 -m agent5 eval RUN_ID               A5 evaluation set vs Ashwin's blind labels (offline)
  python3 -m agent5 eval2 RUN_ID              evaluation v2 after rulings F8/F13: self-contained, mechanisms apart, P4 (offline)
  python3 -m agent5 failure-trigger RUN_ID    SIMULATED 404 at the pre-release check, in a copy (CONTROLLED-FAILURE.md F3)
  python3 -m agent5 change-demo RUN_ID        PLANTED pay change in one posting, in a copy: the old yes is refused (A3)
  python3 -m agent5 eval3 RUN_ID              evaluation v3: v2 plus Ashwin's R5 decision (conflicting locations deferred)
  python3 -m agent5 eval4                     evaluation v4: Ashwin's blind labels on postings he chose (offline)
  python3 -m agent5 attention-demo RUN_ID     PLANTED long queue in a copy: five reviewed, the rest deferred (A6)
  python3 -m agent5 skip-split RUN_ID         filter skips and gate skips counted apart, plus a gate sweep (offline)
  python3 -m agent5 pause --by NAME --reason TEXT   R2: stop run, approve and release until resumed (anyone)
  python3 -m agent5 resume                    R2: interactive only, Ashwin types his name and RESUME
  python3 -m agent5 claimcheck                check every claim in claims/claims.json against its record, and every link (offline)

Started from JS4's agent4 at commit f0f08dda. JS4's seeded demos (race triggers, seeded two-day replay, injection
demo, JS1 import) read JS4's own run folders and stay in ../js4-plan-evidence-memory/.
"""
from __future__ import annotations

import argparse
import re
import sys

from .config import PROJECT_ROOT


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m agent5")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run")
    a = sub.add_parser("approve")
    a.add_argument("run_id")
    a.add_argument("--student", required=True)
    a.add_argument("--statement", required=True)
    c = sub.add_parser("commit")
    c.add_argument("run_id")
    pd = sub.add_parser("planted-demo")
    pd.add_argument("run_id")
    pd.add_argument("--label", default=None, help="suffix for a new output folder; earlier demos are never overwritten")
    g = sub.add_parser("gate")
    gs = g.add_subparsers(dest="gcmd", required=True)
    gs.add_parser("show").add_argument("run_id")
    gs.add_parser("approve").add_argument("run_id")   # interactive only (gate.interactive_approve)
    gs.add_parser("release").add_argument("run_id")
    sub.add_parser("eval").add_argument("run_id")
    sub.add_parser("eval2").add_argument("run_id")
    sub.add_parser("failure-trigger").add_argument("run_id")
    sub.add_parser("change-demo").add_argument("run_id")
    sub.add_parser("claimcheck")
    sub.add_parser("eval3").add_argument("run_id")
    sub.add_parser("attention-demo").add_argument("run_id")
    sub.add_parser("skip-split").add_argument("run_id")
    sub.add_parser("eval4")
    pz = sub.add_parser("pause")
    pz.add_argument("--by", required=True)
    pz.add_argument("--reason", required=True)
    sub.add_parser("resume")
    args = ap.parse_args(argv)
    root = PROJECT_ROOT
    if args.cmd == "run":
        from .run import run
        return run(root, mode="live")
    if args.cmd == "approve":
        from .approve import approve
        return approve(root, args.run_id, args.student, args.statement)
    if args.cmd == "commit":
        from .approve import commit
        from .run import memory_store
        return commit(root, args.run_id, memory_store(root))
    if args.cmd == "planted-demo":
        from .planted import planted_demo
        if args.label and not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", args.label):
            print("refused: --label may use lowercase letters, digits and hyphens only")
            return 2
        name = f"planted-{args.run_id}" + (f"-{args.label}" if args.label else "")
        return planted_demo(root, args.run_id, root / "evidence" / name)
    if args.cmd == "gate":
        from . import gate
        if args.gcmd == "show":
            return gate.show(root, args.run_id)
        if args.gcmd == "approve":
            return gate.interactive_approve(root, args.run_id)
        return gate.release(root, args.run_id)
    if args.cmd == "eval":
        from .evalset import run_eval
        return run_eval(root, args.run_id)
    if args.cmd == "eval2":
        from .evalset2 import run_eval2
        return run_eval2(root, args.run_id)
    if args.cmd == "failure-trigger":
        from .failure import trigger
        return trigger(root, args.run_id)
    if args.cmd == "change-demo":
        from .failure import change_demo
        return change_demo(root, args.run_id)
    if args.cmd == "eval3":
        from .evalset2 import run_eval2
        return run_eval2(root, args.run_id, version=3)
    if args.cmd == "attention-demo":
        from .failure import attention_demo
        return attention_demo(root, args.run_id)
    if args.cmd == "pause":
        from .pause import pause
        return pause(root, args.by, args.reason)
    if args.cmd == "resume":
        from .pause import resume
        return resume(root)
    if args.cmd == "eval4":
        from .evalset4 import run_eval4
        return run_eval4(root)
    if args.cmd == "skip-split":
        from .skipsplit import run_split
        return run_split(root, args.run_id)
    if args.cmd == "claimcheck":
        from .claimcheck import run_check
        return run_check(root)
    return 2


if __name__ == "__main__":
    sys.exit(main())
