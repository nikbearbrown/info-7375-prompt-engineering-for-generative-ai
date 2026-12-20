"""Command line for ARL Scout (console script `scout`; `python -m arl.scout` is an alias).

  uv run scout run --tier fixture --qid fx-q1
      one question; prints each step live, then the gate asks you in the terminal
  uv run scout review [--all | --limit N] [--include-scripts] [--tier fixture|mini]
      the review queue, newest first (20 by default): runs whose last gate decision is a
      defer; runs made by the evaluation and controlled-failure scripts are hidden
  uv run scout review <run_id>
      re-show a deferred proposal through the same gate and the same dispatcher checks
  uv run scout show <run_id>
      a readable timeline of a run from trace.jsonl and gate_trace.jsonl

The flag-only form below still works and means `scout run` (added 2026-12-18; same
behaviour as before):

  uv run python -m arl.scout --tier fixture --qid q1
      one question; prints each step live, then the gate asks you in the terminal
  uv run python -m arl.scout --tier fixture --all --gate auto-defer
      every fixture question with the automatic gate (defer or refuse only) and a summary
  uv run python -m arl.scout --tier mini --qid <dev qid>
      one mini-tier DEV question (MS MARCO, bge-small). Held-out and no-answer qids are
      refused here: they are run once, by the evaluation script.
  add --policy v2 to any of these for CorroboratingPolicy with Verifier v2 (default v1:
  RulePolicy with the v1 Verifier).

Runs are written to runs/<run_id>/ (gitignored). Nothing is written anywhere else.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from arl.config import PROJECT_ROOT
from arl.scout.dispatcher import Dispatcher
from arl.scout.gate import ask_human, auto_decide, fingerprint, human_gate, render_proposal
from arl.scout.loop import RunResult, run_scout
from arl.scout.mini import load_mini, make_split
from arl.scout.policies import CorroboratingPolicy, RulePolicy
from arl.scout.runview import (
    DEFAULT_QUEUE_LIMIT,
    GATE_TRACE_NAME,
    PENDING_NAME,
    TRACE_NAME,
    format_view,
    is_pending,
    pending_runs,
    proposal_from_payload,
    queue_view,
    read_json,
    save_gate_proposal,
    timeline_lines,
    write_report,
)
from arl.scout.tools import (
    MINI_DENSE_LABEL,
    STANDIN_LABEL,
    load_fixture,
    make_fixture_tools,
    make_mini_tools,
)
from arl.scout.untrusted import DISABLED_LABEL

DEFAULT_RUNS_ROOT = PROJECT_ROOT / "runs"
# "interactive" and "human" are the same terminal gate; "human" is kept for older commands.
GATE_MODES = ("interactive", "human", "auto-defer", "auto-refuse")
INTERACTIVE_MODES = ("interactive", "human")
SUBCOMMANDS = ("run", "review", "show")
SUMMARY_COLUMNS = ("qid", "case", "exit_code", "steps", "cited_pids", "gate")
POLICY_VERSIONS = ("v1", "v2")


def make_policy(version: str) -> tuple[Any, str]:
    """(policy, verifier) for a policy version: v1 RulePolicy, v2 CorroboratingPolicy."""
    if version == "v1":
        return RulePolicy(), "v1"
    if version == "v2":
        return CorroboratingPolicy(), "v2"
    raise ValueError(f"policy version must be one of {POLICY_VERSIONS}, got {version!r}")


def format_step(line: dict[str, Any]) -> str:
    """One trace line as a short human-readable row."""
    tool = line["tool"] or "-"
    args = line["args"] or {}
    arg = args.get("query") or args.get("pid") or args.get("path") or ""
    pids = ",".join(line["result_pids"][:5])
    left = line["budget_left"] or {}
    budget = f"steps {left.get('steps', '?')} calls {left.get('tool_calls', '?')}"
    parts = [f"[{line['step']:>2}] {line['decision']:<16} {tool:<14} {line['policy_verdict']:<8}"]
    if arg:
        parts.append(f"{str(arg)[:60]!r}")
    if pids:
        parts.append(f"-> {pids}")
    if line["note"]:
        parts.append(f"({line['note'][:90]})")
    parts.append(f"| left: {budget}")
    return " ".join(parts)


def new_run_id(runs_root: Path, qid: str) -> str:
    """Timestamped, never reused: <YYYYmmddTHHMMSSZ (UTC)>_<qid>[_n]."""
    base = f"{datetime.now(UTC):%Y%m%dT%H%M%SZ}_{qid}"
    run_id, n = base, 2
    while (runs_root / run_id).exists():
        run_id, n = f"{base}_{n}", n + 1
    return run_id


def find_question(questions: list[dict[str, Any]], qid: str) -> dict[str, Any]:
    """Accept 'fx-q1' or the short form 'q1'."""
    for row in questions:
        if row["qid"] in (qid, f"fx-{qid}"):
            return row
    raise SystemExit(f"unknown qid {qid!r}; fixture qids: {[r['qid'] for r in questions]}")


def gate_run(
    result: RunResult,
    tools: dict[str, Callable[..., Any]],
    runs_root: Path,
    mode: str,
    *,
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
) -> str:
    """Send a finished run's proposal through the human gate; return the decision."""
    # Gate writes are traced separately so the run trace keeps "exit" as its last line.
    dispatcher = Dispatcher(
        tools, runs_root=runs_root, run_id=result.run_dir.name, trace_name="gate_trace.jsonl"
    )
    dispatcher.set_proposal(result.proposal)
    if mode in INTERACTIVE_MODES:
        approval = ask_human(result.proposal, input_fn=input_fn, print_fn=print_fn)
    else:
        print_fn(render_proposal(result.proposal))
        approval = auto_decide(result.proposal, mode.removeprefix("auto-"))
    outcome = human_gate(result.proposal, approval, dispatcher)
    print_fn(f"gate: {approval.decision} by {approval.approver} -> {outcome.status}")
    return approval.decision


def gate_and_report(
    result: RunResult,
    tools: dict[str, Callable[..., Any]],
    runs_root: Path,
    mode: str,
    *,
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
) -> str:
    """The CLI's gate step: record the shown proposal, run the gate, write report.md.

    gate_proposal.json and report.md are harness records written here, outside the
    dispatcher; the brief itself is still written only by write_brief after approval.
    """
    save_gate_proposal(result.run_dir, result.proposal)
    decision = gate_run(result, tools, runs_root, mode, input_fn=input_fn, print_fn=print_fn)
    write_report(result.run_dir)
    return decision


def run_one(
    row: dict[str, Any],
    tools: dict[str, Callable[..., Any]],
    runs_root: Path,
    *,
    live: bool,
    print_fn: Callable[[str], None] = print,
    untrusted_check: bool = True,
    dense_label: str = f"{STANDIN_LABEL} (no model)",
    policy_version: str = "v1",
) -> RunResult:
    """Run one question (v1 RulePolicy or v2 CorroboratingPolicy), optionally live."""
    policy, verifier = make_policy(policy_version)
    run_id = new_run_id(runs_root, row["qid"])
    if live:
        kind = row.get("case") or row.get("group", "")
        print_fn(f"\n=== {row['qid']} ({kind}): {row['question']}")
        print_fn(f"run dir: runs/{run_id}  | dense_search = {dense_label}")
    return run_scout(
        row["question"],
        policy=policy,
        tools=tools,
        runs_root=runs_root,
        run_id=run_id,
        on_trace=(lambda line: print_fn(format_step(line))) if live else None,
        untrusted_check=untrusted_check,
        verifier=verifier,
    )


def run_all(
    runs_root: Path,
    gate: str,
    *,
    print_fn: Callable[[str], None] = print,
    input_fn: Callable[[str], str] = input,
    untrusted_check: bool = True,
    policy_version: str = "v1",
) -> list[dict[str, Any]]:
    """Every fixture question through the chosen policy and the gate; one row each."""
    passages, questions = load_fixture()
    tools = make_fixture_tools(passages)
    rows = []
    for row in questions:
        result = run_one(
            row,
            tools,
            runs_root,
            live=False,
            print_fn=print_fn,
            untrusted_check=untrusted_check,
            policy_version=policy_version,
        )
        decision = gate_and_report(
            result, tools, runs_root, gate, input_fn=input_fn, print_fn=print_fn
        )
        rows.append(
            {
                "qid": row["qid"],
                "case": row["case"],
                "exit_code": result.exit_code.name,
                "steps": result.steps,
                "cited_pids": ",".join(c.pid for c in result.proposal.cited) or "-",
                "gate": decision,
            }
        )
    return rows


def format_summary(rows: list[dict[str, Any]]) -> str:
    """A fixed-width table: header, rule, one line per run."""
    widths = {c: max(len(c), *(len(str(r[c])) for r in rows)) for c in SUMMARY_COLUMNS}
    header = "  ".join(c.ljust(widths[c]) for c in SUMMARY_COLUMNS)
    rule = "  ".join("-" * widths[c] for c in SUMMARY_COLUMNS)
    body = ["  ".join(str(r[c]).ljust(widths[c]) for c in SUMMARY_COLUMNS) for r in rows]
    return "\n".join([header, rule, *body])


def add_run_arguments(parser: argparse.ArgumentParser) -> None:
    """The options of `scout run` (and of the flag-only form)."""
    parser.add_argument("--tier", choices=("fixture", "mini"), default="fixture")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--qid", help="one question, e.g. q1 or fx-q1")
    which.add_argument("--all", action="store_true", help="every question in the tier")
    parser.add_argument(
        "--gate",
        choices=GATE_MODES,
        default="interactive",
        help="interactive (the terminal gate; 'human' is the same), auto-defer or auto-refuse",
    )
    parser.add_argument("--runs-root", type=Path, default=DEFAULT_RUNS_ROOT)
    parser.add_argument(
        "--policy",
        choices=POLICY_VERSIONS,
        default="v1",
        help="v1: RulePolicy + lexical Verifier; v2: CorroboratingPolicy + Verifier v2",
    )
    parser.add_argument(
        "--no-untrusted-check",
        action="store_true",
        help=f"{DISABLED_LABEL} (shows the failure the check prevents)",
    )


def build_parser() -> argparse.ArgumentParser:
    """`scout run | review | show`."""
    parser = argparse.ArgumentParser(prog="scout", description="ARL Scout: bounded research agent")
    sub = parser.add_subparsers(dest="command", required=True)
    add_run_arguments(sub.add_parser("run", help="run one question (or --all) through the gate"))
    review = sub.add_parser("review", help="list deferred proposals, or decide one")
    review.add_argument("run_id", nargs="?", help="the run to review; omit to list the queue")
    review.add_argument("--runs-root", type=Path, default=DEFAULT_RUNS_ROOT)
    size = review.add_mutually_exclusive_group()
    size.add_argument("--all", action="store_true", help="list every pending run")
    size.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_QUEUE_LIMIT,
        help=f"list at most N runs, newest first (default {DEFAULT_QUEUE_LIMIT})",
    )
    review.add_argument(
        "--include-scripts",
        action="store_true",
        help="also list runs made by eval_mini.py and controlled_failure.py",
    )
    review.add_argument("--tier", choices=("fixture", "mini"), help="only runs of this tier")
    show = sub.add_parser("show", help="print a run's timeline")
    show.add_argument("run_id")
    show.add_argument("--runs-root", type=Path, default=DEFAULT_RUNS_ROOT)
    return parser


def main(argv: list[str] | None = None) -> None:
    """Entry point for `scout` and `python -m arl.scout`.

    A first argument that is not a subcommand (or -h) means `run`, so the flag-only
    commands used before 2026-12-18 behave exactly as they did.
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in (*SUBCOMMANDS, "-h", "--help"):
        argv = ["run", *argv]
    args = build_parser().parse_args(argv)
    if args.command == "review":
        if args.run_id:
            review_run(args.run_id, args.runs_root)
        else:
            if not args.all and args.limit < 1:
                raise SystemExit("--limit must be at least 1")
            view = queue_view(
                pending_runs(args.runs_root),
                limit=None if args.all else args.limit,
                include_scripts=args.include_scripts,
                tier=args.tier,
            )
            print(format_view(view))
        return
    if args.command == "show":
        print("\n".join(timeline_lines(run_dir_for(args.runs_root, args.run_id))))
        return
    run_command(args)


def run_dir_for(runs_root: Path, run_id: str) -> Path:
    """runs_root/run_id, refusing ids that could point elsewhere."""
    if not run_id or run_id in {".", ".."} or "/" in run_id or "\\" in run_id:
        raise SystemExit(f"invalid run id {run_id!r}")
    run_dir = runs_root / run_id
    if not run_dir.is_dir():
        raise SystemExit(f"no run {run_id!r} under {runs_root}")
    return run_dir


def review_run(
    run_id: str,
    runs_root: Path,
    *,
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
) -> str:
    """Decide a deferred proposal through the same gate and the same dispatcher checks.

    The saved proposal is re-rendered and the decision is recorded in approvals.jsonl; an
    approval then reaches write_brief, which re-checks everything (recorded interactive
    approval, fingerprint, trace sha256, brief.md only). Returns the gate outcome status.
    """
    run_dir = run_dir_for(runs_root, run_id)
    if not is_pending(run_dir):
        print_fn(f"{run_id}: no pending proposal (not deferred, already decided, or briefed)")
        return "not pending"
    saved = read_json(run_dir / PENDING_NAME) or {}
    proposal = proposal_from_payload(saved)
    if fingerprint(proposal) != saved.get("fingerprint"):
        print_fn(
            f"DENIED: {PENDING_NAME} no longer matches the fingerprint it was saved with "
            "(it was edited after the defer). Nothing was shown or written."
        )
        return "denied"
    trace = run_dir / TRACE_NAME
    now = hashlib.sha256(trace.read_bytes()).hexdigest() if trace.is_file() else "missing"
    if now != proposal.trace_sha256:
        print_fn(
            f"WARNING: {TRACE_NAME} has changed since this proposal was saved "
            f"(sha256 now {now[:16]}..., proposal {proposal.trace_sha256[:16]}...). "
            "An approval will be recorded and then denied at the write boundary."
        )
    dispatcher = Dispatcher({}, runs_root=runs_root, run_id=run_id, trace_name=GATE_TRACE_NAME)
    dispatcher.set_proposal(proposal)
    approval = ask_human(proposal, input_fn=input_fn, print_fn=print_fn)
    outcome = human_gate(proposal, approval, dispatcher)
    print_fn(f"gate: {approval.decision} by {approval.approver} -> {outcome.status}")
    if outcome.status == "denied":
        if TRACE_NAME in outcome.reason:
            print_fn(
                f"DENIED: {TRACE_NAME} changed since this proposal was saved, so the approval "
                f"does not cover what is on disk. No brief was written. ({outcome.reason})"
            )
        else:
            print_fn(f"DENIED: {outcome.reason}. No brief was written.")
    write_report(run_dir)
    return outcome.status


def run_command(args: argparse.Namespace) -> None:
    """`scout run`: the behaviour of the original flag-only command."""
    check = not args.no_untrusted_check

    runs_root = args.runs_root
    runs_root.mkdir(parents=True, exist_ok=True)
    if args.tier == "mini":
        run_mini_dev(args.qid, args.all, runs_root, args.gate, check, args.policy)
        return
    name = make_policy(args.policy)[0].name
    print(f"ARL Scout | tier: fixture (synthetic) | policy: {name} ({args.policy}, no LLM calls)")
    print(f"dense_search is a hashing-vector stand-in ({STANDIN_LABEL}), not bge-small")
    print("untrusted-content check: ON" if check else f"*** {DISABLED_LABEL} ***")

    if args.all:
        rows = run_all(runs_root, args.gate, untrusted_check=check, policy_version=args.policy)
        print("\n=== summary ===")
        print(format_summary(rows))
        return

    passages, questions = load_fixture()
    tools = make_fixture_tools(passages)
    row = find_question(questions, args.qid)
    result = run_one(
        row, tools, runs_root, live=True, untrusted_check=check, policy_version=args.policy
    )
    print(
        f"exit: {result.exit_code.name} after {result.steps} steps, "
        f"{result.tool_calls} tool calls, {result.passages_read} passages read\n"
    )
    gate_and_report(result, tools, runs_root, args.gate)


def run_mini_dev(
    qid: str | None, all_: bool, runs_root: Path, gate: str, check: bool, policy_version: str = "v1"
) -> None:
    """One mini-tier dev question, live. Refuses held-out and no-answer qids."""
    if all_:
        raise SystemExit("--tier mini --all is refused; use scripts/eval_mini.py --split dev")
    passages, queries = load_mini()
    split = make_split([q["qid"] for q in queries])
    if qid in split["heldout"] or qid in split["no_answer"]:
        raise SystemExit(f"{qid} is held-out or no-answer; it is not run from the CLI")
    if qid not in split["dev"]:
        raise SystemExit(f"unknown mini qid {qid!r}; dev qids: {split['dev']}")
    row = next(q for q in queries if q["qid"] == qid)
    tools, device = make_mini_tools(passages)
    name = make_policy(policy_version)[0].name
    print(f"ARL Scout | tier: mini (MS MARCO dev/small) | policy: {name} | device={device}")
    print("untrusted-content check: ON" if check else f"*** {DISABLED_LABEL} ***")
    result = run_one(
        row,
        tools,
        runs_root,
        live=True,
        untrusted_check=check,
        dense_label=MINI_DENSE_LABEL,
        policy_version=policy_version,
    )
    print(
        f"exit: {result.exit_code.name} after {result.steps} steps, "
        f"{result.tool_calls} tool calls, {result.passages_read} passages read\n"
    )
    gate_and_report(result, tools, runs_root, gate)
