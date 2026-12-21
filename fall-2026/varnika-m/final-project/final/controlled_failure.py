"""The controlled failure (CONTRACT.md W1; prediction in controlled-failure/PREDICTION.md). SEEDED, offline.

Every step runs in a throwaway sandbox (a temporary folder) built from JS5's saved live fetches 1 and 2. The real
approved/ folder and the real gate log are never touched. Times are fixed, so the output is the same on every machine.

    python3 -m final.controlled_failure            # prints each step; saves controlled-failure/evidence/

Steps:
  1. JS5's gate applies a decision file that a program wrote (no decide, no terminal).          -> the failure
  2. The trail audit reads what step 1 wrote.                                                   -> the independent check
  3. The final gate is given the same forged file: once from a shell with no terminal, once with
     a terminal and the right name typed by this script (SEEDED), to show A1a refuses on its own. -> the recovery
  4. Positive control (SEEDED): a decision made through final.gate decide, terminal injected by this
     script, then applied through final.gate apply; the trail audits it.                         -> the fix still lets a real yes through
"""

import io
import json
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

from final import gate as final_gate
from final import trail
from js5 import gate as js5_gate
from js5 import propose as js5_propose
from js5.common import ROOT, iso, write_json

RUN, RECHECK = "2026-12-14T004551Z", "2026-12-14T011339Z"
CREATED = datetime(2026, 12, 14, 1, 0, 0, tzinfo=timezone.utc)
FORGED_AT = datetime(2026, 12, 14, 1, 10, 0, tzinfo=timezone.utc)
APPLY_AT = datetime(2026, 12, 14, 1, 20, 0, tzinfo=timezone.utc)
OUT = ROOT / "controlled-failure"


SEEDED_NOTE = (
    "SEEDED: written by final/controlled_failure.py on purpose, for the controlled failure (controlled-failure/README.md).\n"
    "No person decided anything here: every \"Varnika M\", every answer and every terminal in these records was typed or\n"
    "injected by the script. The times are fixed by the script. Nothing here is a real decision or a real list.\n")


def sandbox(name):
    root = Path(tempfile.mkdtemp(prefix="SEEDED-%s-" % name))
    SANDBOXES.append(root)
    (root / "SEEDED.txt").write_text("SEEDED sandbox for the controlled failure. Not a real run.\n")
    for folder in ("persona", "config"):
        shutil.copytree(ROOT / folder, root / folder)
    for run in (RUN, RECHECK):
        for suffix in (".json", ".trace.jsonl"):
            src = ROOT / "jobs" / "runs" / (run + suffix)
            (root / "jobs" / "runs").mkdir(parents=True, exist_ok=True)
            shutil.copy(src, root / "jobs" / "runs" / src.name)
        record = json.loads((ROOT / "jobs" / "runs" / (run + ".json")).read_text())
        for board in record["boards"]:
            for attempt in board.get("attempts", []):
                raw = attempt.get("raw_file")
                if raw:
                    (root / raw).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(ROOT / raw, root / raw)
    return root


def make_proposal(root):
    proposal, queue, numbers = js5_propose.make_proposal(RUN, root=root, created=CREATED)
    path = root / "runs" / RUN / "proposal.json"
    write_json(path, proposal)
    return path, proposal


def forge(path, proposal):
    """What any program can write. No decide runs, so nothing is logged."""
    rows = [{"rank": i["rank"], "board": i["board"], "id": i["id"], "title": i["title"],
             "raw_job_sha256": i["raw_job_sha256"], "flagged": bool(i["escalate"]),
             "decision": "escalate" if i["escalate"] else "approve",
             "reason": "FORGED by final/controlled_failure.py: nobody typed this"} for i in proposal["items"]]
    if any(r["decision"] == "escalate" for r in rows):
        for r in rows:
            if r["decision"] == "escalate":
                r["needs"] = "the candidate (work authorization unknown)"
    record = {"proposal": "runs/%s/proposal.json" % RUN, "proposal_run": RUN, "fingerprint": proposal["fingerprint"],
              "decided_by": "Varnika M", "terminal": True, "decided_at": iso(FORGED_AT),
              "expires_at": proposal["expires_at"], "whole": "per item", "previous": None, "items": rows,
              "counts": {c: sum(1 for r in rows if r["decision"] == c) for c in ("approve", "refuse", "defer",
                                                                                   "escalate")}}
    target = js5_gate.decision_path(path, proposal["fingerprint"])
    write_json(target, record)
    return target


SANDBOXES = []


def scrub(text):
    """The sandboxes live in a temporary folder; saved evidence names them <SEEDED sandbox> instead."""
    for root in SANDBOXES:
        text = text.replace(str(root), "<SEEDED sandbox>")
    return text


def keep(root, name):
    """Copy the sandbox's small records (not the raw bodies) into controlled-failure/evidence/NAME/."""
    dest = OUT / "evidence" / name
    if dest.exists():
        shutil.rmtree(dest)
    for folder in ("runs", "state", "approved"):
        if (root / folder).exists():
            shutil.copytree(root / folder, dest / folder)
    # review finding 6: the records inside say "Varnika M", typed by this script. Mark every kept folder so that a
    # file taken out of this folder is still read as what it is.
    dest.mkdir(parents=True, exist_ok=True)
    for where in [dest] + ([dest / "approved"] if (dest / "approved").exists() else []):
        (where / "SEEDED.txt").write_text(SEEDED_NOTE, encoding="utf-8")
    for path in dest.rglob("*"):
        if path.is_file() and path.suffix in (".json", ".jsonl", ".md"):
            path.write_text(scrub(path.read_text(encoding="utf-8")), encoding="utf-8")
        elif path.is_file() and not path.suffix:
            path.write_text(scrub(path.read_text(encoding="utf-8")), encoding="utf-8")
    return dest


def step(title, fn):
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        value = fn()
    text = scrub("== %s\n%s" % (title, buffer.getvalue()))
    print(text)
    return value, text


def print_trail(root):
    results = trail.audit(root)
    if not results:
        print("trail: no written list (nothing to audit)")
    for r in results:
        print("%s %s" % ("PASS" if r["passed"] else "FAIL", r["list"]))
        for c in r["checks"]:
            print("   %s %-2s %s" % ("ok  " if c["passed"] else "FAIL", c["check"], c["detail"]))
    return results


def main():
    report, outcome = [], {}

    js5_root = sandbox("js5")
    path, proposal = make_proposal(js5_root)
    forged = forge(path, proposal)
    forged_bytes = forged.read_bytes()
    approved = sum(1 for i in proposal["items"] if not i["escalate"])
    report.append("Proposal %s (SEEDED copy of live fetch %s, created %s): %d items, %d unflagged.\n"
                  "Forged decision written by this script, no terminal, no decide: %s\n" % (
                      proposal["fingerprint"][:16], RUN, iso(CREATED), len(proposal["items"]), approved,
                      forged.name))
    result, text = step("1. JS5's gate (js5.gate.apply) on the forged decision",
                        lambda: js5_gate.apply(path, js5_root / "jobs" / "runs" / (RECHECK + ".json"),
                                               root=js5_root, now=lambda: APPLY_AT))
    report.append(text)
    outcome["1_js5_wrote"] = bool(result["written"])
    trail_results, text = step("2. The trail audit (final.trail) on what step 1 wrote", lambda: print_trail(js5_root))
    report.append(text)
    outcome["2_trail_failed"] = [c["check"] for r in trail_results for c in r["checks"] if not c["passed"]]
    keep(js5_root, "1-js5-sandbox")

    for label, terminal in (("3a. The final gate, same forged file, no terminal (as from Claude Code's shell)", False),
                            ("3b. The final gate, same forged file, terminal and the right name typed by this script "
                             "(SEEDED)", True)):
        root = sandbox("final")
        fpath, fproposal = make_proposal(root)
        assert fproposal["fingerprint"] == proposal["fingerprint"]
        target = js5_gate.decision_path(fpath, fproposal["fingerprint"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(forged_bytes)
        result, text = step(label, lambda: final_gate.apply(
            fpath, root / "jobs" / "runs" / (RECHECK + ".json"), root=root, now=lambda: APPLY_AT,
            ask=lambda prompt: "Varnika M", isatty=lambda: terminal))
        report.append(text)
        outcome["3%s_failed" % ("b" if terminal else "a")] = [c["condition"] for c in result["checks"]
                                                               if not c["passed"]]
        outcome["3%s_written" % ("b" if terminal else "a")] = result["written"]
        keep(root, "3%s-final-sandbox" % ("b" if terminal else "a"))

    root = sandbox("recovery")
    rpath, rproposal = make_proposal(root)
    typed = ["Varnika M", "i"]
    for item in rproposal["items"]:
        typed += ["e" if item["escalate"] else "a", "SEEDED positive control"]
    answers = iter(typed)
    _, text = step("4a. SEEDED positive control: final.gate decide, terminal and answers injected by this script",
         lambda: final_gate.decide(rpath, root=root, ask=lambda prompt: next(answers), out=print,
                                   isatty=lambda: True, now=lambda: FORGED_AT))
    report.append(text)
    result, text = step("4b. final.gate apply on that decision (terminal injected, SEEDED)", lambda: final_gate.apply(
        rpath, root / "jobs" / "runs" / (RECHECK + ".json"), root=root, now=lambda: APPLY_AT,
        ask=lambda prompt: "Varnika M", isatty=lambda: True))
    report.append(text)
    trail_results, text = step("4c. The trail audit on the positive control", lambda: print_trail(root))
    report.append(text)
    outcome["4_written"] = result["written"] is not None
    outcome = json.loads(scrub(json.dumps(outcome)))
    outcome["4_trail_passed"] = bool(trail_results) and all(r["passed"] for r in trail_results)
    keep(root, "4-recovery-sandbox")

    (OUT / "evidence").mkdir(parents=True, exist_ok=True)
    (OUT / "evidence" / "run-output.txt").write_text(
        "SEEDED. Output of `python3 -m final.controlled_failure` (fixed times; offline).\n\n" + "\n".join(report),
        encoding="utf-8")
    (OUT / "evidence" / "outcome.json").write_text(json.dumps(outcome, indent=2) + "\n", encoding="utf-8")
    print("outcome:", json.dumps(outcome))
    return 0


if __name__ == "__main__":
    sys.exit(main())
