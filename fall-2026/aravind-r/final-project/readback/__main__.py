"""Command line (CONTRACT.md §13): python3 -m readback <command> ...

Exit 0: completed (including normal stops and an evaluation that missed its bar).
Exit 1: execution or integrity error. Exit 2: invalid invocation or refused operation.
"""
import argparse
import sys

from . import ami


class Parser(argparse.ArgumentParser):
    def error(self, message):  # invalid invocation -> exit 2 (argparse's default too, made explicit)
        self.print_usage(sys.stderr)
        self.exit(2, "%s: error: %s\n" % (self.prog, message))


def build():
    ap = Parser(prog="readback")
    sub = ap.add_subparsers(dest="cmd", required=True, parser_class=Parser)

    p = sub.add_parser("convert-ami", help="copy the AMI case study into the generic input format")
    p.add_argument("--source", default="_source")
    p.add_argument("--out", default="data/ami")

    p = sub.add_parser("run", help="run or resume the loop on the dev split")
    p.add_argument("--data", required=True)
    p.add_argument("--split", required=True, choices=["dev", "heldout"])
    p.add_argument("--provider", required=True, choices=["fixture", "claude-cli"])
    p.add_argument("--fixture-scenario", default="default")
    p.add_argument("--inject")
    p.add_argument("--budget", type=int, default=150)
    p.add_argument("--out-root", required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--resume", action="store_true")

    p = sub.add_parser("gate", help="approve, refuse, defer or rewrite the active card")
    p.add_argument("--run", required=True)
    p.add_argument("--card", required=True)
    p.add_argument("--sha", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--approve", action="store_true")
    g.add_argument("--refuse", action="store_true")
    g.add_argument("--defer", action="store_true")
    g.add_argument("--rewrite", metavar="TEXT")
    p.add_argument("--answer", choices=["A", "B"])

    ev = sub.add_parser("eval", help="planted-ambiguity or held-out evaluation")
    evs = ev.add_subparsers(dest="which", required=True, parser_class=Parser)
    p = evs.add_parser("planted")
    p.add_argument("--data", required=True)
    p.add_argument("--cases", required=True)
    p.add_argument("--split", required=True, choices=["dev", "heldout"])
    p.add_argument("--provider", required=True, choices=["fixture", "claude-cli"])
    p.add_argument("--out-root", required=True)
    p.add_argument("--budget", type=int, default=150)
    p.add_argument("--approve-sha")
    p = evs.add_parser("heldout")
    p.add_argument("--data", required=True)
    p.add_argument("--provider", required=True, choices=["fixture", "claude-cli"])
    p.add_argument("--rubric-v0", help="base rubric (default: the dataset's rubric-v0.md)")
    p.add_argument("--rubric-v1", required=True)
    p.add_argument("--approve-sha", required=True)
    p.add_argument("--out-root", required=True)
    p.add_argument("--budget", type=int, default=150)

    p = sub.add_parser("report", help="write a static HTML report (no JavaScript) from a run's ledger, "
                                      "or the start-here index of committed runs")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--run")
    g.add_argument("--index", metavar="OUT_ROOT", help="write OUT_ROOT/index.html listing the committed runs")
    p.add_argument("--out")
    return ap


def main(argv=None):
    args = build().parse_args(argv)
    if args.cmd == "convert-ami":
        try:
            written = ami.convert(args.source, args.out)
        except ami.ConvertError as e:
            print("convert-ami: refused: %s" % e, file=sys.stderr)
            return 2
        for rel, status in written:
            print("%s\t%s" % (status, rel))
        return 0
    if args.cmd == "run":
        from .loop import run
        return run(args.data, args.split, args.provider, args.out_root, args.run_id,
                   fixture_scenario=args.fixture_scenario, inject=args.inject, budget=args.budget,
                   resume=args.resume)
    if args.cmd == "gate":
        return gate_cmd(args)
    if args.cmd == "eval" and args.which == "heldout":
        from .heldout import run_heldout
        return run_heldout(args.data, args.provider, args.rubric_v1, args.approve_sha, args.out_root,
                           budget=args.budget, rubric_v0=args.rubric_v0)
    if args.cmd == "eval" and args.which == "planted":
        from .planted import run_planted
        return run_planted(args.data, args.cases, args.split, args.provider, args.out_root,
                           budget=args.budget, approve_sha=args.approve_sha)
    if args.cmd == "report":
        from .report import write_index, write_report
        if args.index:
            return write_index(args.index, args.out)
        return write_report(args.run, args.out)
    return 2


def gate_cmd(args):
    from .canon import canonical
    from .gate import Gate, GateRefused
    from .inputs import InputError
    from .ledger import LedgerError
    from .loop import DISPLAY_KEYS, print_card
    from .policy import PolicyDenied

    action = "approve" if args.approve else "refuse" if args.refuse else "defer" if args.defer else "rewrite"
    if args.answer and action not in ("approve", "rewrite"):
        print("refused: --answer goes with --approve or --rewrite only")
        return 2
    try:
        gate = Gate(args.run)
    except (LedgerError, InputError, OSError, StopIteration) as e:
        print("integrity error: %s" % e)
        return 1
    try:
        result, info = gate.decide(args.card, args.sha, action, answer=args.answer, text=args.rewrite)
    except GateRefused as e:
        print("%s: %s" % (e.result, e))
        return 2
    except (PolicyDenied, InputError) as e:
        print("refused: %s" % e)
        return 2
    print(("SEEDED · " if gate.seeded else "") + result)
    if result == "rewritten":
        print("author: human · implements: %s" % (
            args.answer or "not declared (your --answer at approval is recorded as your declaration)"))
        print_card(info, sys.stdout)
    elif result == "applied":
        print("wrote %s (sha256 %s)" % (info["rubric_version"], info["rubric_sha256"]))
        print("Continue with: python3 -m readback run ... --run-id <same> --resume")
    return 0


if __name__ == "__main__":
    sys.exit(main())
