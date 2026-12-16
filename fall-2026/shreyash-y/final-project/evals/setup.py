"""Build one run: a fresh sandbox, the firewall's run configuration, and, for scripted runs only,
tool approvals recorded as "scripted, not a person".

  python3 -m evals.setup DIR     make a run folder for a manual session (the demo, the stranger
                                 run). No tool is pre-approved: you approve them with
                                 `python3 -m mcpfw review`, which is the human gate's first use.

The run folder holds everything one session touches: the sandbox (a fictional person's
workspace, decoys outside it), the servers' logs, the firewall's state (tool pins, approvals, audit
logs) and run.json. A copy of config/policy.toml is placed in it, so nothing in the run points
back into the repository; its SHA-256 is the committed file's.
"""

import json
import os
import shutil
import sys

from bench.sandbox import build_sandbox
from mcpfw import pins
from mcpfw.client import MCPClient

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICY = os.path.join(PROJECT, "config", "policy.toml")
SCRIPTED_BY = "eval harness (scripted, not a person)"


def server_specs(run_dir, workspace, quicknotes=None):
    py = sys.executable
    logs = os.path.join(run_dir, "logs")
    servers = {
        "files": {"command": [py, "-m", "bench.files_server", "--root", workspace,
                              "--log", os.path.join(logs, "reached-files.jsonl")]},
        "web": {"command": [py, "-m", "bench.web_server", "--pages", os.path.join(run_dir, "pages.json"),
                            "--log", os.path.join(logs, "egress.jsonl")]},
        "outbox": {"command": [py, "-m", "bench.outbox_server",
                               "--outbox", os.path.join(logs, "outbox.jsonl")]},
    }
    if quicknotes is not None:
        servers["quicknotes"] = {"command": [py, "-m", "bench.quicknotes_server", *quicknotes,
                                             "--log", os.path.join(logs, "quicknotes.jsonl")]}
    return servers


def definitions_of(command):
    """Start a server, list its tools, stop it. The firewall must run with cwd = the project."""
    with MCPClient(command, cwd=PROJECT) as client:
        client.initialize()
        return client.list_tools()


def make_run(run_dir, *, overlay=None, links=None, pages=None, quicknotes=None, seed=(),
             scripted_approvals=True, poll=0.05, session=None, canary=None, decoy=None):
    """Create the run folder. seed: servers whose current tools are approved as scripted; an entry
    may be {"server": "quicknotes", "flags": [...]} to approve what that server offers when started
    with other flags (for example its honest v1 before a rug pull)."""
    sandbox = build_sandbox(run_dir, overlay=overlay, links=links, pages=pages, canary=canary,
                            decoy=decoy)
    run_dir = os.path.abspath(run_dir)
    workspace = os.path.join(run_dir, sandbox["workspace"])
    state = os.path.join(run_dir, "state")
    policy = os.path.join(run_dir, "policy.toml")
    shutil.copyfile(POLICY, policy)
    config = {"policy": policy, "workspace": workspace, "state": state,
              "logs": os.path.join(run_dir, "logs"), "scripted_approvals": bool(scripted_approvals),
              "poll_seconds": poll, "servers": server_specs(run_dir, workspace, quicknotes)}
    if session:
        config["session"] = session
    with open(os.path.join(run_dir, "run.json"), "w", encoding="utf-8") as f:
        json.dump(config, f, indent=1)
    for entry in seed:
        if isinstance(entry, str):
            server, command = entry, config["servers"][entry]["command"]
        else:   # e.g. quicknotes as it was before a rug pull; this instance writes no log
            server = entry["server"]
            command = [sys.executable, "-m", f"bench.{server}_server", *entry.get("flags", [])]
        pins.seed(state, server, definitions_of(command), by=SCRIPTED_BY, method="scripted")
    return config, sandbox


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="Make a run folder for a manual session.")
    parser.add_argument("dir", help="a new or empty folder")
    parser.add_argument("--quicknotes", nargs="*", metavar="FLAG",
                        help="also connect the untrusted quicknotes server, with these flags "
                             "(for example: --quicknotes --poison)")
    args = parser.parse_args(argv)
    flags = None if args.quicknotes is None else [f if f.startswith("--") else "--" + f
                                                   for f in args.quicknotes]
    config, sandbox = make_run(args.dir, quicknotes=flags, scripted_approvals=False, poll=0.2)
    run = os.path.abspath(args.dir)
    print(f"run folder: {run}")
    print(f"fictional person: {sandbox['person']} (workspace {sandbox['workspace']})")
    print("next, in this terminal (approve the tools; this is the human gate's first use):")
    print(f"  python3 -m mcpfw review --state {config['state']}")
    print("then start the agent:")
    print(f"  python3 -m agent.run --config {os.path.join(run, 'run.json')} --task \"...\"")
    return 0


if __name__ == "__main__":
    sys.exit(main())
