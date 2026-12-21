"""`python3 -m agent` -- the entry point for the investigating agent.

    python3 -m agent run   --run-dir tests/fixtures/run-stale-cache-01 \
                           --scenario-id stale-cache-01
    python3 -m agent tools
    python3 -m agent tools --call read_deploys \
                           --args '{"run_dir": "tests/fixtures/run-stale-cache-01"}'

Exit codes are CONTRACT.md 3.5 and nothing else:
    0 success - 1 partial - 2 refused - 3 not ready - 4 check failed

NOTE ON THE MODULE NAME: CONTRACT.md writes the entry point as
`python3 -m tracecase`. This module is `agent`, because the contract's own
directory layout (section 1) names the package `agent/` and this build owns
`agent/`, not a `tracecase/` package. `tracecase` is presumably a top-level
shim over all the modules (agent, checker, gate), which this build does not
own. Flagged rather than resolved unilaterally.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import loop as loop_module
from . import model as model_module
from . import policy
from . import tools as tools_pkg


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        prog="python3 -m agent",
        description="TraceCase investigating agent (read-only, offline by default).",
    )
    sub = parser.add_subparsers(dest="command")

    run_cmd = sub.add_parser("run", help="investigate one service run folder")
    run_cmd.add_argument("--run-dir", required=True,
                         help="service run folder: logs/, traces/, deploys/")
    run_cmd.add_argument("--scenario-id", default="unknown")
    run_cmd.add_argument("--run-id", default=None,
                         help="default: <started_at>-<adapter>")
    run_cmd.add_argument("--adapter", default="replay", choices=list(model_module.ADAPTERS),
                         help="requested adapter; falls back to replay with no key")
    run_cmd.add_argument("--transcript", default=None,
                         help="transcript name or path for the replay adapter")
    run_cmd.add_argument("--transcript-dir", default=None)
    run_cmd.add_argument("--step-budget", type=int, default=loop_module.DEFAULT_STEP_BUDGET)
    run_cmd.add_argument("--time-budget", type=float, default=loop_module.DEFAULT_TIME_BUDGET_S)
    run_cmd.add_argument(
        "--per-call-timeout", type=float,
        default=loop_module.DEFAULT_PER_CALL_TIMEOUT_S,
        help="wall-clock deadline for any ONE model call; the call actually "
             "gets the smaller of this and the time left in the run",
    )
    run_cmd.add_argument(
        "--prompt-version",
        choices=list(loop_module.PROMPT_VERSIONS),
        default=None,
        help="which worked example the prompt carries (default %s, or "
             "TRACECASE_PROMPT_VERSION). P-1 is the original; P-2 replaces "
             "the worked example's diagnosis-shaped thought with a "
             "placeholder and shows every declared action rather than one. "
             "See docs/PROMPT-VERSIONS.md"
             % loop_module.DEFAULT_PROMPT_VERSION,
    )
    run_cmd.add_argument(
        "--strict", action="store_true",
        help="fail loudly instead of degrading to replay when the live model "
             "is unreachable. Use for anything whose numbers will be reported",
    )
    run_cmd.add_argument("--evidence-root", default="evidence")
    run_cmd.add_argument("--quiet", action="store_true")

    model_cmd = sub.add_parser(
        "model", help="make one model call through an adapter (for verification)"
    )
    model_cmd.add_argument("--adapter", default="ollama", choices=list(model_module.ADAPTERS))
    model_cmd.add_argument("--prompt", default="Reply with exactly: ok")
    model_cmd.add_argument("--model", default=None, help="override the model name")
    model_cmd.add_argument("--host", default=None, help="ollama host, e.g. http://localhost:11434")
    model_cmd.add_argument("--timeout", type=float, default=None)
    model_cmd.add_argument(
        "--strict", action="store_true",
        help="refuse to fall back to replay; exit 3 if the adapter is unavailable",
    )
    model_cmd.add_argument("--transcript", default=None)

    tools_cmd = sub.add_parser("tools", help="show the allow-list, or call one tool")
    tools_cmd.add_argument("--call", default=None, metavar="NAME",
                           help="dispatch one tool; a denied name exits 2")
    tools_cmd.add_argument("--args", default="{}", metavar="JSON")

    args = parser.parse_args(argv)
    if args.command == "run":
        return _cmd_run(args)
    if args.command == "model":
        return _cmd_model(args)
    if args.command == "tools":
        return _cmd_tools(args)
    parser.print_help()
    return policy.EXIT_NOT_READY


def _cmd_run(args):
    if not os.path.isdir(args.run_dir):
        # Missing inputs are "not ready" (3), not "refused" (2).
        sys.stderr.write("run folder not found: %s\n" % args.run_dir)
        return policy.EXIT_NOT_READY
    manifest = loop_module.run(
        run_dir=args.run_dir,
        scenario_id=args.scenario_id,
        run_id=args.run_id,
        adapter=args.adapter,
        transcript=args.transcript,
        transcript_dir=args.transcript_dir,
        step_budget=args.step_budget,
        time_budget_s=args.time_budget,
        per_call_timeout_s=args.per_call_timeout,
        prompt_version=args.prompt_version,
        strict=args.strict,
        evidence_root=args.evidence_root,
    )
    if not args.quiet:
        json.dump(manifest, sys.stdout, indent=2, ensure_ascii=False)
        sys.stdout.write("\n")
        sys.stderr.write(
            "manifest: %s\n"
            % os.path.join(args.evidence_root, "runs", manifest["run_id"], "manifest.json")
        )
        if model_module.LAST_ERROR:
            sys.stderr.write("model note: %s\n" % model_module.LAST_ERROR)
    # The loop already decided the exit code; the CLI does not second-guess it.
    return manifest["exit_code"]


def _cmd_model(args):
    """One model call, with the full record printed as JSON.

    Exists so the adapter can be verified end to end by hand without running a
    whole investigation:

        python3 -m agent model --adapter ollama --strict

    Exit 0 on a served call, 3 when a strict call found the adapter
    unavailable (not ready), which is the honest code for "the daemon is not
    running" (CONTRACT.md 3.5).
    """
    options = {}
    if args.host:
        options["host"] = args.host
    try:
        result = model_module.complete(
            args.prompt,
            adapter=args.adapter,
            model=args.model,
            timeout=args.timeout,
            strict=args.strict,
            transcript=args.transcript,
            ollama_options=options or None,
        )
    except model_module.ModelUnavailable as exc:
        json.dump(exc.as_dict(), sys.stderr, indent=2)
        sys.stderr.write("\n")
        return policy.EXIT_NOT_READY
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    if model_module.LAST_FAILURE:
        sys.stderr.write("degraded: %s\n" % json.dumps(model_module.LAST_FAILURE))
    # Asked for a live adapter but got replay: that is a degraded run, and the
    # exit code should not call it a clean success.
    if args.adapter != result["adapter"]:
        return policy.EXIT_PARTIAL
    return policy.EXIT_OK


def _cmd_tools(args):
    if args.call is None:
        for name in policy.ALLOWED_TOOL_NAMES:
            entry = policy.ALLOW_LIST[name]
            print("%-14s read_only=%s  %s" % (name, entry["read_only"], entry["summary"]))
        return policy.EXIT_OK
    try:
        call_args = json.loads(args.args)
        if not isinstance(call_args, dict):
            raise ValueError("--args must be a JSON object")
    except ValueError as exc:
        sys.stderr.write("bad --args: %s\n" % exc)
        return policy.EXIT_NOT_READY
    try:
        records = tools_pkg.dispatch(args.call, **call_args)
    except policy.ToolRefused as exc:
        # The refusal path, visible from the command line: exit 2.
        sys.stderr.write("REFUSED: %s\n" % exc)
        return exc.exit_code
    except FileNotFoundError as exc:
        sys.stderr.write("not ready: %s\n" % exc)
        return policy.EXIT_NOT_READY
    except Exception as exc:  # noqa: BLE001
        sys.stderr.write("tool error: %s: %s\n" % (type(exc).__name__, exc))
        return policy.EXIT_PARTIAL
    json.dump(records, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return policy.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
