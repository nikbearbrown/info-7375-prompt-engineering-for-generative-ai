"""README Checker command line.

  python -m checker plan FIXTURE_DIR --out OUT_DIR [--independent 3,5]
      Claude lists the steps (checked against the README), preflight runs, and the gate
      screen is written to OUT_DIR/gate.md. Nothing is executed.
  python -m checker decide OUT_DIR
      A person reads the gate screen and types approve, refuse or defer, plus the code shown.
  python -m checker run OUT_DIR
      Runs only if the approval matches what is on disk now, and only once.
"""
import argparse
import json
import os
import sys

from . import claude_call
from .extraction import build_prompt as extract_prompt, parse_extraction
from .gate import GateError, build_packet, check_before_run, fingerprint, mark_used, record, render
from .loop import Limits, run_loop
from .report import write_run
from .sandbox import Sandbox
from .steps import Step
from .verdicts import ContractError, Policy

IMAGE = "python:3.11-slim"
NETWORK = "none"


class Asker:
    """Calls Claude and saves every raw reply under OUT_DIR/claude/."""

    def __init__(self, out, purpose):
        self.dir = os.path.join(out, "claude")
        os.makedirs(self.dir, exist_ok=True)
        self.purpose, self.n = purpose, len(os.listdir(self.dir))

    def __call__(self, prompt):
        raw = claude_call.call(prompt)
        self.n += 1
        with open(os.path.join(self.dir, f"{self.n:02d}-{self.purpose}.json"), "w") as f:
            json.dump({"prompt": prompt, **raw}, f, indent=2)
        return claude_call.result_text(raw)


def _save(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)


def _load(path):
    with open(path) as f:
        return json.load(f)


def cmd_plan(a):
    readme_path = os.path.join(a.fixture, "README.md")
    readme = open(readme_path).read()
    os.makedirs(a.out, exist_ok=True)
    ask, prompt, steps, errors, calls = Asker(a.out, "extract"), extract_prompt(readme), None, [], 0
    for _ in range(2):  # Lavanya R's rule 3: retry once with the validation error
        calls += 1
        try:
            text = ask(prompt)
            if text is None:
                raise ContractError("no reply text (the Claude call failed)")
            steps = parse_extraction(text, readme)
            break
        except ContractError as e:
            errors.append(str(e))
            prompt = extract_prompt(readme) + f"\n\nYour previous reply broke the required format: {e}\nReply again."
    if steps is None:
        _save(os.path.join(a.out, "plan-failed.json"), {"errors": errors})
        print("Claude's step list broke the contract twice; nothing to show at the gate:\n- " + "\n- ".join(errors))
        return 2
    indep = {int(x) for x in a.independent.split(",") if x.strip()} if a.independent else set()
    for s in steps:
        s.independent = s.id in indep
    packet = build_packet(readme_path, readme, steps, Policy(), a.image, NETWORK, Limits())
    fp = fingerprint(packet)
    _save(os.path.join(a.out, "gate.json"), {"packet": packet, "fingerprint": fp, "fixture": a.fixture,
                                             "claude_calls": calls, "extraction_errors": errors})
    with open(os.path.join(a.out, "gate.md"), "w") as f:
        f.write(render(packet, fp))
    print(render(packet, fp))
    print(f"Saved {a.out}/gate.md. Nothing has run. Next: python -m checker decide {a.out}")
    return 0


def _packet_now(g):
    """Rebuild what would run now from the files on disk, to compare with what was approved."""
    p = g["packet"]
    readme = open(p["readme_path"]).read()
    steps = [Step(s["id"], s["readme_line"], s["text"], s["command"], s["promised_output"], s["independent"])
             for s in p["steps"]]
    return build_packet(p["readme_path"], readme, steps, Policy(), p["image"], p["network"], Limits()), steps, readme


def cmd_decide(a):
    g = _load(os.path.join(a.out, "gate.json"))
    now, _, _ = _packet_now(g)
    if fingerprint(now) != g["fingerprint"]:
        print("The README or settings changed since this gate screen was made. Run plan again.")
        return 2
    print(render(g["packet"], g["fingerprint"]))
    choice = input("Type approve, refuse or defer: ").strip().lower()
    code = input("Type the code shown at the top of the screen: ").strip()
    who = input("Your name: ").strip()
    try:
        appr = record(choice, g["packet"], g["fingerprint"], code, who)
    except GateError as e:
        print(f"Not recorded: {e}")
        return 2
    _save(os.path.join(a.out, "approval.json"), appr)
    print(f"Recorded: {choice} by {who} at {appr['at']} for fingerprint {g['fingerprint'][:8]}.")
    return 0


def cmd_run(a):
    g = _load(os.path.join(a.out, "gate.json"))
    appr_path = os.path.join(a.out, "approval.json")
    if not os.path.exists(appr_path):
        print("No decision recorded at the gate. Run: python -m checker decide " + a.out)
        return 2
    appr = _load(appr_path)
    now, steps, readme = _packet_now(g)
    try:
        check_before_run(appr, now)
    except GateError as e:
        print(f"Not run: {e}")
        return 2
    _save(appr_path, mark_used(appr))  # one approval, one run: used before anything executes
    p = g["packet"]
    res = run_loop(steps, readme, lambda: Sandbox(p["image"], network=None if p["network"] == "none" else p["network"]),
                   Asker(a.out, "judge"), Limits(), fixture=g["fixture"], calls_already=g["claude_calls"])
    with open(os.path.join(a.out, "trace.jsonl"), "w") as f:
        for e in res.trace:
            f.write(json.dumps(e) + "\n")
    path = write_run(a.out, p["readme_path"], res.rows, [
        f"Gate: {appr['decision']} by {appr['approver']} at {appr['at']}, fingerprint `{appr['fingerprint'][:8]}`",
        f"Image: `{p['image']}`, network: `{p['network']}`",
        f"Stopped because: {res.stop_reason}",
        f"Claude calls: {res.calls_used} of {Limits().max_calls} (including step extraction); time: {res.seconds} s",
    ])
    print(open(path).read())
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m checker")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("fixture")
    p.add_argument("--out", required=True)
    p.add_argument("--independent", default="")
    p.add_argument("--image", default=IMAGE)
    d = sub.add_parser("decide")
    d.add_argument("out")
    r = sub.add_parser("run")
    r.add_argument("out")
    a = ap.parse_args(argv)
    return {"plan": cmd_plan, "decide": cmd_decide, "run": cmd_run}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
