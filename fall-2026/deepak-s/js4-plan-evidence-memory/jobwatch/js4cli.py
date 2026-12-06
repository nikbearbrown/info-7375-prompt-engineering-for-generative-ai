"""JS4 commands under the one entry point `python -m jobwatch` (PLAN.md section 1).

    python -m jobwatch memory init --run runs/20261125T200226Z
    python -m jobwatch notes init
    python -m jobwatch diff --run runs/R
    python -m jobwatch liveness --run runs/R
    python -m jobwatch claims --run runs/R
    python -m jobwatch check --run runs/R [--summary fixtures/seeded/SEEDED_...json]
    python -m jobwatch memory commit --run runs/R --expect-version K
    python -m jobwatch workers --run runs/R [--race]
    python -m jobwatch report --run runs/R

Exit codes: 0 ok, 1 error or refusal, 6 stale write rejected, 7 recount mismatch.
"""
import argparse

JS4_COMMANDS = ("memory", "notes", "diff", "liveness", "claims", "check", "workers", "report")


def build_parser():
    p = argparse.ArgumentParser(prog="python -m jobwatch", description="JS4: plan, evidence, memory.")
    sub = p.add_subparsers(dest="command", required=True)
    m = sub.add_parser("memory", help="the versioned memory state/seen.json")
    msub = m.add_subparsers(dest="action", required=True)
    mi = msub.add_parser("init", help="write version 1 from a committed run (once)")
    mi.add_argument("--run", required=True)
    mi.add_argument("--dataset", default=None)
    mc = msub.add_parser("commit", help="S8: the guarded (compare-and-swap) state write")
    mc.add_argument("--run", required=True)
    mc.add_argument("--expect-version", type=int, required=True)
    mc.add_argument("--record", default="state_write.json",
                    help="result file name in runs/R/js4/ (a stale-write demonstration uses its own name)")
    n = sub.add_parser("notes", help="the shared notes file")
    nsub = n.add_subparsers(dest="action", required=True)
    nsub.add_parser("init", help="write notes/notes.json version 0 (once)")
    for name, helptext in (("diff", "S4: diff the run's dataset against state"),
                           ("liveness", "S5: per-posting lookups for gone candidates, within budget"),
                           ("claims", "S6: claims per posting, each with its producer"),
                           ("report", "S10: the run report")):
        sp = sub.add_parser(name, help=helptext)
        sp.add_argument("--run", required=True)
    c = sub.add_parser("check", help="S7: evidence checks and the trace recount")
    c.add_argument("--run", required=True)
    c.add_argument("--summary", default=None, help="recount this summary file against the run's trace instead")
    w = sub.add_parser("workers", help="S9: worker A (Greenhouse) and worker B (Lever, Ashby) write notes")
    w.add_argument("--run", required=True)
    w.add_argument("--race", action="store_true", help="both workers read the same notes version first (premortem)")
    return p


def main(argv, *, transport=None):
    from jobwatch import js4steps as s

    try:
        args = build_parser().parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    try:
        if args.command == "memory" and args.action == "init":
            return s.memory_init(args.run, dataset=args.dataset)
        if args.command == "memory":
            return s.memory_commit(args.run, args.expect_version, record=args.record)
        if args.command == "notes":
            return s.notes_init()
        if args.command == "diff":
            return s.diff(args.run)
        if args.command == "liveness":
            return s.liveness(args.run, transport=transport)
        if args.command == "claims":
            return s.claims(args.run)
        if args.command == "check":
            return s.check(args.run, summary_path=args.summary)
        if args.command == "workers":
            return s.workers(args.run, race=args.race)
        return s.report(args.run)
    except Exception as e:  # reported, never retried identically
        print(f"jobwatch: {args.command}: ERROR: {type(e).__name__}: {e}")
        return 1
