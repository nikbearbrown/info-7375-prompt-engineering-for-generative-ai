"""Command line. Run every command from the JS4 folder.

  python3 -m agent4 run                       S1-S6, LIVE (two GETs to boards-api.greenhouse.io, plus rechecks)
  python3 -m agent4 approve RUN_ID --student "NAME" --statement "TEXT"
  python3 -m agent4 commit RUN_ID             S7
  python3 -m agent4 import-js1                write the labeled historical JS1 klaviyo memory (offline)
  python3 -m agent4 premortem-trigger         SEEDED: trigger the PREMORTEM.md failure (offline, saved responses)
  python3 -m agent4 premortem-trigger-dec6    SEEDED: Ashwin's premortem trigger (MY-DECISIONS Part B)
  python3 -m agent4 seeded-day 1|2            SEEDED memory replay: day 1 = 2026-11-09, day 2 = 2026-12-06 (offline)
  python3 -m agent4 planted-demo RUN_ID [--label L]  PLANTED errors on copies of a real run's report/claims (offline)
  python3 -m agent4 injection-demo            SEEDED: planted injection text in a real posting is data, not instructions
  python3 -m agent4 approve|commit RUN_ID --root seeded-memory-nov9-dec6 ...   S7 for the seeded memory
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import PROJECT_ROOT


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m agent4")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run")
    a = sub.add_parser("approve")
    a.add_argument("run_id")
    a.add_argument("--student", required=True)
    a.add_argument("--statement", required=True)
    a.add_argument("--root", default=None)
    c = sub.add_parser("commit")
    c.add_argument("run_id")
    c.add_argument("--root", default=None)
    pd = sub.add_parser("planted-demo")
    pd.add_argument("run_id")
    pd.add_argument("--label", default=None, help="suffix for a new output folder; earlier demos are never overwritten")
    sub.add_parser("injection-demo")
    d = sub.add_parser("seeded-day")
    d.add_argument("day", type=int, choices=(1, 2))
    sub.add_parser("import-js1")
    sub.add_parser("premortem-trigger")
    sub.add_parser("premortem-trigger-dec6")
    args = ap.parse_args(argv)
    root = PROJECT_ROOT
    if getattr(args, "root", None):
        if args.root != "seeded-memory-nov9-dec6":
            print("refused: --root may only name the seeded memory folder seeded-memory-nov9-dec6")
            return 2
        root = PROJECT_ROOT / args.root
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
    if args.cmd == "import-js1":
        from .historical import import_js1
        return import_js1(root)
    if args.cmd == "premortem-trigger":
        from .race import premortem_trigger
        return premortem_trigger(root, root / "premortem/trigger-2026-11-30")
    if args.cmd == "planted-demo":
        from .planted import planted_demo
        import re
        if args.label and not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", args.label):
            print("refused: --label may use lowercase letters, digits and hyphens only")
            return 2
        name = f"planted-{args.run_id}" + (f"-{args.label}" if args.label else "")
        return planted_demo(root, args.run_id, root / "evidence" / name)
    if args.cmd == "injection-demo":
        from .injection import injection_demo
        return injection_demo(root, root / "evidence" / "injection-2026-12-06")
    if args.cmd == "seeded-day":
        from .replay import replay_day
        return replay_day(root, args.day)
    if args.cmd == "premortem-trigger-dec6":
        from .race import premortem_trigger_dec6
        return premortem_trigger_dec6(root, root / "premortem/trigger-2026-12-06-ashwin")
    return 2


if __name__ == "__main__":
    sys.exit(main())
