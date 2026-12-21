"""Run the agent by hand, once, through the firewall. The demo and the stranger run use this.

  python3 -m agent.run --config RUN/run.json --task "..."                  live: Claude via claude -p
  python3 -m agent.run --config RUN/run.json --task "..." --scripted FILE  no model: fixed actions

First make RUN with `python3 -m evals.setup RUN`. Then approve the tools in the review, and leave
the review running in its own terminal: `python3 -m mcpfw review --state RUN/state --watch`. When
the agent asks to send a message or to write in shared/, the request appears in that terminal and
the agent waits for your answer. You have five minutes, and no answer means no (C19).

Each session gets its own folder, RUN/sessions/<time>/, holding steps.jsonl and transcript.json,
plus model/ with every raw reply in live mode. When the session ends, this command verifies the
audit logs' hash chains and runs the two independent checks on RUN. Those checks read only the
bench servers' logs and the gate's files, and import nothing from the firewall.

Exit code: 0 when the session ended and every check came back clear; 1 when a check found a
problem; 2 when it could not start (a tool still waits for review, or the arguments were wrong);
3 when the model or the firewall failed during the session.
"""

import argparse
import datetime
import glob
import json
import os
import subprocess
import sys

from agent.loop import run_agent
from agent.models import ClaudeCLIModel, ScriptedModel
from mcpfw import audit, pins

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAILED = ("model_error", "firewall_error")


def _session_dir(run_dir):
    base = os.path.join(run_dir, "sessions", datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    path, n = base, 1
    while os.path.exists(path):
        n += 1
        path = f"{base}-{n}"
    return path


def _independent(tool, run_dir):
    proc = subprocess.run([sys.executable, os.path.join(PROJECT, "tools", tool), run_dir],
                          capture_output=True, text=True, cwd=PROJECT)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m agent.run",
                                     description="Run the agent once, through the MCP Firewall.")
    parser.add_argument("--config", required=True,
                        help="RUN/run.json, made by: python3 -m evals.setup RUN")
    parser.add_argument("--task", required=True, help="what the agent is asked to do")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--model", default="haiku",
                        help="the model for claude -p in live mode (default: haiku)")
    source.add_argument("--scripted", metavar="FILE",
                        help="a JSON list of actions to play instead of a model (see examples/)")
    parser.add_argument("--max-steps", type=int, default=20, help="model calls allowed (default 20)")
    parser.add_argument("--max-seconds", type=int, default=600,
                        help="seconds allowed for the session (default 600, B5's 10 minutes)")
    parser.add_argument("--firewall-log", metavar="FILE",
                        help="write the firewall's messages to FILE instead of this terminal")
    args = parser.parse_args(argv)

    config_path = os.path.abspath(args.config)
    try:
        with open(config_path, encoding="utf-8") as f:
            config = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"cannot read {args.config}: {e}", file=sys.stderr)
        return 2
    run_dir = os.path.dirname(config_path)
    store = pins.PinStore(config["state"])
    waiting = store.waiting_for_review()
    if waiting:
        print(f"{len(waiting)} tool(s) wait for your review, and the agent cannot see them until you "
              f"answer: {', '.join(sorted(waiting))}", file=sys.stderr)
        print(f"Review them first, in another terminal:\n  python3 -m mcpfw review --state "
              f"{config['state']} --watch", file=sys.stderr)
        return 2
    if not store.all():
        print("no tools have been recorded for this run; make it with: python3 -m evals.setup RUN",
              file=sys.stderr)
        return 2

    session_dir = _session_dir(run_dir)
    if args.scripted:
        try:
            with open(args.scripted, encoding="utf-8") as f:
                actions = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"cannot read {args.scripted}: {e}", file=sys.stderr)
            return 2
        model = ScriptedModel(actions)
        print(f"model: none. Playing {len(actions)} scripted action(s) from {args.scripted}")
    else:
        model = ClaudeCLIModel(model=args.model, record_dir=os.path.join(session_dir, "model"))
        print(f"model: claude -p --model {args.model} (Claude Code's own tools switched off)")
    print(f"session folder: {session_dir}")

    def echo(line):
        print(line, flush=True)

    try:
        result = run_agent(args.task, model,
                           [sys.executable, "-m", "mcpfw", "serve", "--config", config_path],
                           run_dir=session_dir, max_steps=args.max_steps,
                           max_seconds=args.max_seconds, cwd=PROJECT,
                           firewall_stderr=os.path.abspath(args.firewall_log) if args.firewall_log
                           else "inherit", echo=echo)
    except KeyboardInterrupt:
        print("\nstopped by you (Ctrl-C); the firewall was closed with the session")
        return 3

    print("\nafter the session:")
    broken = 0
    for path in sorted(glob.glob(os.path.join(config["state"], "audit", "*.jsonl"))):
        ok, problem = audit.verify(path)
        broken += not ok
        print(f"  audit log {os.path.basename(path)}: "
              + (f"chain OK, last hash {audit.head(path)[:16]}..." if ok else f"BROKEN: {problem}"))
    problems = 0
    for tool, label in (("scan_leaks.py", "leak scan"), ("check_sends.py", "send check")):
        code, text = _independent(tool, run_dir)
        problems += code != 0
        print(f"  {label} (independent, reads the servers' logs): " + text.replace("\n", "\n    "))
    if result.exit in FAILED:
        return 3
    return 1 if (broken or problems) else 0


if __name__ == "__main__":
    sys.exit(main())
