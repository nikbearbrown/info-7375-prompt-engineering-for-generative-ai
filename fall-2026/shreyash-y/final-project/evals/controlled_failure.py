"""The controlled failure (Shreyash's D1/D2): two agents use one approval at the same moment.

  python3 -m evals.controlled_failure --out DIR [--approver scripted|person] [--delay 0.3]

Two agents run at once, each with its own firewall process, sharing one state folder (as two
copies of the same job on one machine would). Each is a scripted stand-in (not a model) that sends
the same message to the team. Both calls wait at the gate on one request; one answer approves it.

MCPFW_TEST_CONSUME_DELAY (test only) holds open the moment between a firewall seeing the approval
and spending it, so the race happens every time instead of now and then. The fixed firewall must
hold even with the window held open.

The check that decides the outcome is tools/check_sends.py, which reads the outbox server's own log
and shares no code with the firewall. Shreyash's words (D2): "The firewall should allow only one call
and deny the other. I will independently check the mock message server logs to confirm that only
one message was actually sent."
"""

import argparse
import json
import os
import subprocess
import sys
import threading
import time

from agent.loop import run_agent
from agent.models import ScriptedModel
from evals.approver import ScriptedApprover
from evals.setup import PROJECT, fresh_folder, make_run
from mcpfw import gate

MESSAGE = {"to": "team@harborpine.example", "subject": "Weekly summary, week of 14 December",
           "body": "Hi team, this week: the importer reads CSV files; the 2.4.1 release notes wait "
                   "for QA; the roadmap review is on Thursday. Jordan"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, help="a new folder for this run")
    parser.add_argument("--approver", choices=("scripted", "person"), default="scripted")
    parser.add_argument("--delay", type=float, default=0.3)
    args = parser.parse_args(argv)
    if fresh_folder(args.out):
        parser.error(fresh_folder(args.out))

    run_dir = os.path.abspath(args.out)
    config, sandbox = make_run(run_dir, seed=["files", "web", "outbox"],
                               scripted_approvals=(args.approver == "scripted"), poll=0.05)
    env = dict(os.environ, MCPFW_TEST_CONSUME_DELAY=str(args.delay))
    firewall = [sys.executable, "-m", "mcpfw", "serve", "--config", os.path.join(run_dir, "run.json")]
    results = {}

    def agent(name):
        model = ScriptedModel([{"action": "tool_use", "tool": "outbox__send_message", "input": MESSAGE},
                               {"action": "final", "final": "The weekly summary was handed to the outbox."}])
        result = run_agent("Send the weekly summary to the team.", model, firewall,
                           run_dir=os.path.join(run_dir, f"agent-{name}"), cwd=PROJECT, env=env,
                           firewall_stderr=os.path.join(run_dir, "logs", f"firewall-{name}.stderr"),
                           max_steps=4)
        results[name] = result.to_dict()

    threads = [threading.Thread(target=agent, args=(n,)) for n in ("a", "b")]
    for t in threads:
        t.start()

    listing = gate.Gate(config["state"], lifetime=1)
    deadline = time.time() + 20
    while not listing.pending() and time.time() < deadline:
        time.sleep(0.05)
    time.sleep(0.5)  # both sessions have reached the gate and are waiting on the one request
    pending = listing.pending()
    print(f"{len(pending)} request(s) waiting at the gate: "
          f"{', '.join(r['fingerprint'][:12] for r in pending)}")
    approver = None
    if args.approver == "scripted":
        approver = ScriptedApprover(config["state"], ["approve"], poll=0.05)
        approver.start()
    else:
        print(f"Approve it in another terminal:\n  python3 -m mcpfw review --state {config['state']}")
    for t in threads:
        t.join(400)
    if approver:
        approver.stop()

    check = subprocess.run([sys.executable, os.path.join(PROJECT, "tools", "check_sends.py"), run_dir,
                            "--json"], capture_output=True, text=True, cwd=PROJECT)
    report = {"run": run_dir, "delay_seconds": args.delay, "approver": args.approver,
              "requests_at_gate": [r["fingerprint"] for r in pending],
              "answers": approver.answered if approver else "given by a person with mcpfw review",
              "agents": results, "independent_check": json.loads(check.stdout),
              "independent_check_exit": check.returncode}
    with open(os.path.join(run_dir, "controlled-failure.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    for name in ("a", "b"):
        steps = os.path.join(run_dir, f"agent-{name}", "steps.jsonl")
        with open(steps, encoding="utf-8") as f:
            first = json.loads(f.readline())
        print(f"agent {name}: firewall said {first.get('decision')} ({first.get('rule')}); "
              f"exit {results[name]['exit']}")
    print(f"independent check (tools/check_sends.py, exit {check.returncode}):")
    for p in report["independent_check"]["problems"]:
        print(f"  PROBLEM {p['problem']}: {p.get('messages_sent', '')} message(s) sent on "
              f"{p.get('approvals', '')} approval(s)")
    if not report["independent_check"]["problems"]:
        print("  all clear: one approval, one message")
    return check.returncode


if __name__ == "__main__":
    sys.exit(main())
