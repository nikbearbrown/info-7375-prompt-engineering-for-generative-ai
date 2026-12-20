"""Command line: python3 -m job_agent run | run-one | filter | check-resume | private, and the JS5 approval gate's
propose | review | decide | use | revoke | gate-status (job_agent/approval_cli.py, APPROVAL.md).

run      the loop over the boards in boards.json (GATE.md). Exit 0 finished, 1 incomplete,
         4 budget-exhausted, 2 broken input, 3 refused.
run-one  layer 1's watch of the one OpenAI board (CONTRACT.md), kept as it was. Exit 0 done,
         1 no answer, 2 broken input, 3 refused.
filter   layer 3 (JS3): FILTER.md's filter on the newest saved answer of each board, offline. Writes
         js3/filter-run/<UTC time>/ (verdicts.json, report.md). Exit 0 done, 2 broken input, 3 refused.
private  private mode on the author's real profile (PERSONAL.md), only with --private-dir. Its run
         exits as `run` does.
gate     the approval gate's six commands (APPROVAL.md, "Commands"). Exit 0 done, 1 not yet, 2 broken
         input, 3 refused.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import CONTRACT_VERSION, approval_cli, claude_judge, filter_run, gate, loop, plan, policy, resume, watch
from . import search as search_mod
from . import filter as filter_mod
from .errors import BrokenInput, NoAnswer, Refused
from .judges import PROMPTS, Judges
from .personal import cli as personal_cli

REPO = Path(__file__).resolve().parent.parent
DEFAULT_RESUME = REPO / "persona" / "jane-doe.json"
DEFAULT_BOARDS = REPO / "boards.json"
DEFAULT_STATE_DIR = REPO / "state"
DEFAULT_STATE = DEFAULT_STATE_DIR / "seen.json"
DEFAULT_RUNS = REPO / "runs"


def files_policy(repo: Path = REPO) -> policy.Files:
    """GATE.md, Permission policy: writes only in runs/ and state/; reads in the folders the loop needs."""
    return policy.Files(repo, write_roots=["runs", "state"],
                        read_roots=["persona", "prompts", "boards.json", "boards", "state", "runs"])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m job_agent", description="Job-Search Agent, layers 1 and 2.")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="one run of the loop over the boards in the list (GATE.md)")
    run.add_argument("--boards", type=Path, default=DEFAULT_BOARDS)
    run.add_argument("--resume", type=Path, default=DEFAULT_RESUME)
    run.add_argument("--state", type=Path, default=DEFAULT_STATE_DIR, help="the folder of board states")
    run.add_argument("--runs", type=Path, default=DEFAULT_RUNS)
    run.add_argument("--replay", type=Path, help="a saved run folder: read its saved answers instead of fetching; "
                     "labeled as a replay, and it needs its own --state and --runs inside state/ and runs/")
    run.add_argument("--approve", metavar="REASON", help="approve a write GATE.md allows only with approval "
                     "(replacing or deleting a board's state); the reason goes into the trace")
    for name in ("boards", "requests", "claude-calls", "seconds"):
        run.add_argument(f"--max-{name}", type=int, help="lower this budget for one run (raising it is refused)")
    run.add_argument("--prompt", type=Path, default=PROMPTS / "baseline.txt", help="the Claude judge's prompt contract")
    run.add_argument("--model", default=claude_judge.DEFAULT_MODEL, help="the Claude judge's model")

    one = commands.add_parser("run-one", help="layer 1: one run of the watch on the OpenAI board (CONTRACT.md)")
    one.add_argument("--resume", type=Path, default=DEFAULT_RESUME)
    one.add_argument("--state", type=Path, default=DEFAULT_STATE)
    one.add_argument("--runs", type=Path, default=DEFAULT_RUNS)
    one.add_argument("--replay", type=Path, help="read a saved response instead of fetching; labeled as a replay, "
                     "and it needs its own --state and --runs")
    one.add_argument("--prompt", type=Path, default=PROMPTS / "baseline.txt", help="the Claude judge's prompt contract")
    one.add_argument("--model", default=claude_judge.DEFAULT_MODEL, help="the Claude judge's model")

    flt = commands.add_parser("filter", help="layer 3: FILTER.md's filter on the newest saved answer of each board")
    flt.add_argument("--runs", type=Path, default=DEFAULT_RUNS, help="the run folders to take saved answers from")
    flt.add_argument("--boards", type=Path, default=DEFAULT_BOARDS)
    flt.add_argument("--resume", type=Path, default=DEFAULT_RESUME, help="the profile whose facts the filter reads")
    flt.add_argument("--rules", type=Path, default=filter_mod.FILTER_MD, help="the filter document (Section 7 is read)")
    flt.add_argument("--filter-version", default=None, help="a FILTER.md version to apply, such as 1.0 (default: the newest)")
    flt.add_argument("--out", type=Path, default=filter_run.DEFAULT_OUT, help="where the run folder is written")

    srch = commands.add_parser("search", help="layer 4 (PLAN.md): one watcher's run: fetch, diff, filter, summary, the "
                                              "independent check, then notes and memory")
    srch.add_argument("--worker", required=True, choices=plan.WORKERS)
    srch.add_argument("--state", type=Path, default=DEFAULT_STATE_DIR, help="the memory and notes folder")
    srch.add_argument("--runs", type=Path, default=DEFAULT_RUNS)
    srch.add_argument("--replay", type=Path, help="a saved run folder whose answers are read instead of fetching; "
                                                  "only with its own --state and --runs")
    srch.add_argument("--label", help="what a run in its own folders is (staged, seeded, planted ...); required there")
    srch.add_argument("--approve", metavar="REASON", help="approve the first new-format memory version of a board")
    srch.add_argument("--changed", metavar="WHAT", help="say what changed since a refused run with the same answers")
    srch.add_argument("--pause-before-write", type=float, default=0, metavar="SECONDS",
                      help="a staged run only: pause between building a version and creating it")
    for name in ("boards", "requests", "seconds", "notes"):
        srch.add_argument(f"--max-{name}", type=int, help="lower this budget for one run (raising it is refused)")

    check = commands.add_parser("check-resume", help="validate a résumé and run nothing else")
    check.add_argument("path", type=Path, nargs="?", default=DEFAULT_RESUME)
    personal_cli.add_parser(commands)
    approval_cli.add_parsers(commands)
    args = parser.parse_args(argv)
    try:
        if args.command == "check-resume":
            resume.load(args.path)
            print(f"{args.path.name}: a valid fictional persona for contract v{CONTRACT_VERSION}")
            return 0
        if args.command == "run-one":
            return _run_one(args)
        if args.command == "filter":
            return _filter(args)
        if args.command == "search":
            return _search(args)
        if args.command == "private":
            return personal_cli.main(args)
        if args.command in approval_cli.COMMANDS:
            return approval_cli.main(args)
        return _run_loop(args)
    except Refused as exc:
        print(exc, file=sys.stderr)
        return gate.REFUSED_CODE
    except BrokenInput as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return gate.BROKEN_INPUT_CODE
    except NoAnswer as exc:  # layer 1 only: nothing was saved, the state is unchanged
        print(f"stopped: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:  # a file the run needed could not be read or written; the state is unchanged
        print(f"stopped: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1 if args.command == "run-one" else gate.BROKEN_INPUT_CODE


def _run_loop(args) -> int:
    budgets = gate.Budgets().lowered(boards=args.max_boards, requests=args.max_requests,
                                     claude_calls=args.max_claude_calls, seconds=args.max_seconds)
    if args.replay is not None and (_same(args.state, DEFAULT_STATE_DIR) or _same(args.runs, DEFAULT_RUNS)):
        raise Refused("refused: a replay needs its own --state and --runs, so it never mixes with the live runs")
    summary = loop.run(boards_path=args.boards, resume_path=args.resume, state_root=args.state, runs_root=args.runs,
                       files=files_policy(), judges=Judges(prompt=args.prompt, model=args.model), budgets=budgets,
                       approve=args.approve or None, replay=args.replay)
    return summary["exit_code"]


def _search(args) -> int:
    budgets = gate.Budgets().lowered(boards=args.max_boards, requests=args.max_requests, seconds=args.max_seconds)
    live = _same(args.state, DEFAULT_STATE_DIR) and _same(args.runs, DEFAULT_RUNS)
    if not live and (_same(args.state, DEFAULT_STATE_DIR) or _same(args.runs, DEFAULT_RUNS)):
        raise Refused("refused: a run in its own folders needs both its own --state and its own --runs")
    report = search_mod.search(worker=args.worker, files=search_mod.files_policy(), state_root=args.state,
                               runs_root=args.runs, live=live, label=args.label, approve=args.approve or None,
                               changed=args.changed or None, replay=args.replay, pause=args.pause_before_write,
                               budgets=budgets,
                               notes_budget=plan.NOTES_PER_RUN if args.max_notes is None else args.max_notes)
    return report["exit_code"]


def _filter(args) -> int:
    profile = resume.load(args.resume)
    shown = str(args.resume.resolve()).replace(str(Path.home()), "~")
    result = filter_run.run(runs_root=args.runs, boards_path=args.boards, out_root=args.out, rules_path=args.rules,
                            profile=profile, profile_label=shown, rules_version=args.filter_version)
    fates = result["summary"]["fates"]
    print(f"filter run {result['meta']['run_id']}: {result['summary']['postings']} postings, {fates.get('kept', 0)} "
          f"kept, {fates.get('rejected', 0)} rejected, {fates.get('cannot_tell', 0)} cannot tell; shortlist "
          f"{result['summary']['shortlist_size']}. Wrote {result['out']}")
    return 0


def _run_one(args) -> int:
    if args.replay is not None and (_same(args.state, DEFAULT_STATE) or _same(args.runs, DEFAULT_RUNS)):
        raise Refused("refused: a replay needs its own --state and --runs, so it never mixes with the live runs")
    watch.run(resume_path=args.resume, state_path=args.state, runs_root=args.runs, replay=args.replay,
              judge=Judges(prompt=args.prompt, model=args.model))
    return 0


def _same(a: Path, b: Path) -> bool:
    return Path(a).resolve() == Path(b).resolve()


if __name__ == "__main__":
    sys.exit(main())
