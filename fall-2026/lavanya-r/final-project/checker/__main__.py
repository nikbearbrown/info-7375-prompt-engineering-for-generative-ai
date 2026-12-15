"""Command line: python -m checker run FIXTURE_DIR --out OUT_DIR

Today's runner, before the agent loop exists: code-block steps only, no Claude call.
A failed command therefore gets "blocked: no Claude judgment", by Lavanya R's rule that
an unconfirmed cause is never called a README defect.
"""
import argparse
import os
import sys

from .extract import extract_code_steps
from .report import write_run
from .sandbox import Sandbox
from .verdicts import Policy, decide, not_run_after, preflight


def run(fixture, out, image):
    readme = os.path.join(fixture, "README.md")
    steps = extract_code_steps(open(readme).read())
    policy, rows, stopped = Policy(), [], {}
    with Sandbox(image) as box:
        box.copy_in(fixture)
        for s in steps:
            if s.id in stopped:
                rows.append({"step": s, "verdict": None, "status": "not run", "receipt": None,
                             "why": f"stopped by step {stopped[s.id].stopped_by}"})
                continue
            v = preflight(s, policy)
            r = None
            if v is None:
                r = box.run(s.command, readme_line=s.readme_line)
                v = decide(s, r, claude_reply=None)
            rows.append({"step": s, "verdict": v, "status": "ran" if v.ran else "decided before running", "receipt": r})
            if v.label in ("fail", "blocked"):
                stopped.update(not_run_after(steps, s.id))
    return write_run(out, readme, rows, [
        f"Image: `{image}`, network: none",
        "Mode: code blocks only, no Claude judgment (agent loop not built yet)",
    ])


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m checker")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("fixture")
    r.add_argument("--out", required=True)
    r.add_argument("--image", default="python:3.11-slim")
    a = ap.parse_args(argv)
    print(run(a.fixture, a.out, a.image))


if __name__ == "__main__":
    sys.exit(main())
