"""Command line.

    python3 -m stringwatch check  <project> --out <dir> [--suggester rule|claude|replay]
                                  [--driver rule|claude]
    python3 -m stringwatch show   g1|g2 --out <dir>
    python3 -m stringwatch decide g1|g2 --out <dir> --decision approve|refuse|defer
                                  --approver NAME --reason TEXT --fingerprint PREFIX
    python3 -m stringwatch review <project> --out <dir>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import gate
from .driver import ClaudeDriver
from .errors import GateBlocked, PolicyRefused
from .loop import Agent
from .policy import Policy
from .report import review


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="stringwatch")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="run the agent on a Unity project")
    c.add_argument("project", type=Path)
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--suggester", choices=("rule", "claude", "replay"), default="rule")
    c.add_argument("--driver", choices=("rule", "claude"), default="rule",
                   help="who picks the next step; code still enforces every limit")
    c.add_argument("--replay-file", type=Path,
                   help="for --suggester replay: JSON mapping a written name to a fix")

    s = sub.add_parser("show", help="print what a gate decides on, with its fingerprint")
    s.add_argument("gate", choices=("g1", "g2"))
    s.add_argument("--out", type=Path, required=True)

    d = sub.add_parser("decide", help="record a person's decision at a gate")
    d.add_argument("gate", choices=("g1", "g2"))
    d.add_argument("--out", type=Path, required=True)
    d.add_argument("--project", type=Path, required=True)
    d.add_argument("--decision", choices=gate.DECISIONS, required=True)
    d.add_argument("--approver", required=True)
    d.add_argument("--reason", required=True)
    d.add_argument("--fingerprint", required=True,
                   help=f"the first {gate.PREFIX} characters shown by `show`")
    d.add_argument("--recheck-after")

    r = sub.add_parser("review", help="mark the report reviewed if G2 matches it")
    r.add_argument("project", type=Path)
    r.add_argument("--out", type=Path, required=True)

    a = p.parse_args(argv)
    try:
        if a.cmd == "check":
            replay = json.loads(a.replay_file.read_text()) if a.replay_file else None
            agent = Agent(a.project, a.out, a.suggester, replay=replay)
            if a.driver == "claude":
                agent.driver = ClaudeDriver(agent.policy)
            state = agent.run()
            print(f"exit: {state.exit}  findings: {len(state.findings)}  "
                  f"scripts: {len(state.scripts_checked)}  used: {state.used}")
            if state.exit_detail:
                print(f"detail: {state.exit_detail}")
            print(f"report: {a.out / 'report.md'}")
            return 0 if state.exit == "done" else 2
        if a.cmd == "show":
            print(gate.show(a.out, a.gate.upper()))
            return 0
        if a.cmd == "decide":
            policy = Policy(a.project.resolve(), a.out.resolve())
            rec = gate.decide(policy, a.out, a.gate.upper(), a.decision, a.approver,
                              a.reason, a.fingerprint, a.recheck_after)
            print(f"recorded: {rec['decision']} on {rec['fingerprint'][:12]}")
            return 0
        if a.cmd == "review":
            state = review(a.project, a.out)
            print(f"G2: {state}")
            return 0 if state == "approved" else 2
    except (GateBlocked, PolicyRefused) as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
