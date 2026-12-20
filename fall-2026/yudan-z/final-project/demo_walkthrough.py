"""Silent-demo helper: prints an English caption before each step, then runs the real command. Press Enter to go on.
It only runs commands that are also in the README; it does nothing the README does not.

python demo_walkthrough.py
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = "demo-video"
ENV = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")


def caption(n, text):
    print("\n" + "=" * 100)
    print(f"  STEP {n}. {text}")
    print("=" * 100)
    input("  [press Enter] ")


def sh(args):
    shown = ["python" if a == sys.executable else a for a in args]   # do not show the local user path on screen
    print("\n$ " + " ".join(shown) + "\n")
    subprocess.call(args, cwd=ROOT, env=ENV)


def show(path, first=None):
    print(f"\n$ type {path}\n")
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    print("\n".join(lines[:first] if first else lines))


caption(1, "A job-search agent for a FICTIONAL student, Mira. It reads 4 public job boards, removes postings its rules\n"
           "  say are wrong, and proposes at most 10. A person must approve with a passphrase. It never applies or sends anything.\n"
           "  (Silent recording: the captions are the narration.)")
caption(2, "THE LOOP, on SYNTHETIC boards: observe (read boards; an off-list 'smtp' board is REFUSED by the policy),\n"
           "  decide (rules), act (check each posting, write a proposal), record (memory), stop (budget, not a model).")
# the synthetic demo has its own memory (runs/final-state-fixture/, git-ignored). Earlier demo takes remembered
# their rejections, which changed the item numbers; start each recording from an empty synthetic memory.
shutil.rmtree(os.path.join(ROOT, "runs", "final-state-fixture"), ignore_errors=True)
sh([sys.executable, "-m", "agent.final", "run", "--run", RUN, "--fixture", "fixtures/demo"])
caption(3, "Every step is logged: observe -> decide -> act -> record -> exactly one stop.")
show(f"runs/{RUN}/loop.jsonl")
caption(4, "THE REAL RUN (2026-12-19/20): 1,372 live postings, 1,253 skipped, 10 proposed.")
show("runs/terminal/final-live-run.txt")
caption(5, "The review sheet I read: fingerprint + confirm code. I REJECTED item 9: 'U.S. Person Required'.\n"
           "  No rule caught it; it was caught in review (I first named the wrong item; items 1-6 not re-read).")
show("runs/final-live-20261219/REVIEW-SHEET.md", first=12)
show("runs/approvals/final-live-20261219-93aa3f07eb5c-2026-12-20T012708Z.json")
prop = json.load(open(os.path.join(ROOT, "runs", RUN, "proposal.json"), encoding="utf-8"))
fp = prop["fingerprint"][:12]
n_bad = next(i for i, it in enumerate(prop["items"], 1) if it["key"].endswith("/f-9"))
caption(6, f"THE HUMAN GATE: I refuse the demo proposal and reject item {n_bad} (a keyword-stuffed sales job).\n"
           f"  It asks for MY passphrase (not shown). The decision is bound to fingerprint {fp}.")
sh([sys.executable, "-m", "agent.final", "decide", "--run", RUN, "--decision", "refuse", "--confirm", fp,
    "--reject-items", str(n_bad), "--note", f"demo: item {n_bad} is a keyword-stuffed sales job"])
caption(7, "The gate's check: REFUSED. A synthetic run can never be approved (P4).")
sh([sys.executable, "-m", "agent.final", "check", "--run", RUN])
caption(8, "THE CONTROLLED FAILURE, predicted before the code: old rules (v4) propose a posting whose deadline passed.\n"
           "  Triggered on purpose -> the gate's check catches it and quotes the sentence -> v5 rules skip it -> I reviewed it.")
show("runs/terminal/controlled-failure-final.txt")
caption(9, "DECISION: NARROW. The held-out set showed no gain from the new rules; a separate review found 7 real bugs\n"
           "  (now fixed and tested). I keep reading every posting myself. Thank you.")
