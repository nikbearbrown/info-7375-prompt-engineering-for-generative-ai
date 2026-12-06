"""Command line. Run every command from the JS4 folder.

  python3 -m agent4 run                       S1-S6, LIVE (two GETs to boards-api.greenhouse.io, plus rechecks)
  python3 -m agent4 approve RUN_ID --student "NAME" --statement "TEXT"
  python3 -m agent4 commit RUN_ID             S7
  python3 -m agent4 import-js1                write the labeled historical JS1 klaviyo memory (offline)
  python3 -m agent4 premortem-trigger         SEEDED: trigger the PREMORTEM.md failure (offline, saved responses)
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
    c = sub.add_parser("commit")
    c.add_argument("run_id")
    sub.add_parser("import-js1")
    sub.add_parser("premortem-trigger")
    sub.add_parser("premortem-trigger-dec6")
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
    if args.cmd == "import-js1":
        from .historical import import_js1
        return import_js1(root)
    if args.cmd == "premortem-trigger":
        from .race import premortem_trigger
        return premortem_trigger(root, root / "premortem/trigger-2026-11-30")
    if args.cmd == "premortem-trigger-dec6":
        from .race import premortem_trigger_dec6
        return premortem_trigger_dec6(root, root / "premortem/trigger-2026-12-06-ashwin")
    return 2


if __name__ == "__main__":
    sys.exit(main())
