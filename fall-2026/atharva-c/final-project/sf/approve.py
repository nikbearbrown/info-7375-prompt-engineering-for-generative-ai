"""The human's command: review a proposal and record approve / reject / defer.

    python -m sf.approve out/<run> --approver atharva

This is not agent code. It is the only writer of approvals/ (role "approve"). It shows each test's
SQL and its counts, asks "reviewed? [y/N]" per test, shows the fingerprint, and asks you to type
its first 12 characters, so the yes is bound to exactly what was on screen.

    python -m sf.approve out/<run> --approver demo --simulated --decision approve --yes-all --file <path>
        demos and failure cases only: writes "simulated": true, which sf.export always refuses.

Nothing checks that the person typing is who --approver says (SIGNOFF.md > Not checked).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sf import gate as G
from sf import spec as SP
from sf.loop import utc
from sf.policy import Policy, guarded_append

APPROVALS = "approvals/approvals.jsonl"


def main(argv=None, inp=input) -> int:
    ap = argparse.ArgumentParser(prog="python -m sf.approve")
    ap.add_argument("run")
    ap.add_argument("--approver", required=True)
    ap.add_argument("--decision", choices=["approve", "reject", "defer"])
    ap.add_argument("--note", default="")
    ap.add_argument("--simulated", action="store_true")
    ap.add_argument("--yes-all", action="store_true", help="with --simulated only")
    ap.add_argument("--file", help="with --simulated only: write here instead of approvals/")
    a = ap.parse_args(argv)
    if (a.yes_all or a.file) and not a.simulated:
        raise SystemExit("--yes-all and --file are for simulated approvals only")
    root = Path.cwd()
    run = Path(a.run)
    prop = json.loads((run / "proposal.json").read_text())
    fp = G.fingerprint(prop)
    if fp != prop["fingerprint"]:
        print(f"REFUSING: proposal.json fingerprints to {fp[:12]} but says {prop['fingerprint'][:12]} (edited?)")
        return 3
    print(f"Proposal {prop['run_id']} from proposer '{prop['proposer']}', loop exit '{prop['loop_exit']}'.")
    print(f"Dev faults caught: {prop['dev_caught']}; NOT caught: {prop['dev_uncaught'] or 'none'}\n")
    reviewed = []
    for i, t in enumerate(prop["suite"], 1):
        row = prop["scorecard"][t["id"]]
        print(f"[{i}/{len(prop['suite'])}] {t['id']}  ({t['type']}, error_if {t['error_if']})")
        print(f"    why: {t.get('rationale', '')}")
        print("    " + SP.compile_sql(t, "trips", sandbox=False))
        print("    counts: " + ", ".join(f"{k}={v}" for k, v in row.items()))
        if a.simulated and a.yes_all:
            reviewed.append(t["id"])
        elif inp("    reviewed? [y/N] ").strip().lower() == "y":
            reviewed.append(t["id"])
        print()
    print(f"Fingerprint: {fp}")
    if not a.simulated:
        typed = inp("Type the first 12 characters of the fingerprint: ").strip()
        if typed != fp[:12]:
            print("Does not match. Nothing recorded.")
            return 3
    decision = a.decision or inp("Decision [approve/reject/defer]: ").strip().lower()
    if decision not in ("approve", "reject", "defer"):
        print("Unknown decision. Nothing recorded.")
        return 3
    note = a.note or ("" if a.simulated else inp("Note (optional): ").strip())
    row = {"fingerprint": fp, "run_id": prop["run_id"], "approver": a.approver, "decision": decision,
           "reviewed": reviewed, "n_tests": len(prop["suite"]), "at": utc(), "note": note, "simulated": a.simulated}
    if a.file:
        dest = guarded_append(Policy(root, "evaluate"), a.file, json.dumps(row))    # simulated rows: out/ only
    else:
        dest = guarded_append(Policy(root, "approve"), root / APPROVALS, json.dumps(row))
    print(f"Recorded {decision} for {fp[:12]} ({len(reviewed)}/{len(prop['suite'])} reviewed) -> {dest}")
    if decision == "approve":
        print(f"  next: python -m sf.export {run}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
