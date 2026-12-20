# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/GATES.md sections 2, 3, 5, 7 and 8.6, packet/PLAN.md
# sections 4, 7.8 and 9.5, and tests/test_review_cli.py (commit 320cb417).
"""Owner review of the persistent human-review queue, separately from (after) the evaluation run.

Usage (from the final-project folder):
    python3 -m agent.review_cli --run-dir RUN_DIR                    list pending proposals
    python3 -m agent.review_cli --run-dir RUN_DIR --proposal ID      review one proposal

The owner sees the exact proposal and its full SHA-256 fingerprint, chooses APPROVE, REFUSE or DEFER, gives a
reason and types the full fingerprint. The decision is recorded by agent/gate.py with role "owner" and
decision_source "human"; there is no option to change either. Approval accepts the reviewed evidence for local
use only. The agent loop never imports this module (GATES.md 8.1).
"""

import argparse
import hashlib
import json
import pathlib
import sys

from agent import gate

DECISION_PROMPT = "Decision (APPROVE, REFUSE or DEFER; blank to skip): "
REASON_PROMPT = "Reason: "
FINGERPRINT_PROMPT = "Type the full proposal fingerprint (SHA-256) to confirm: "


def _proposals(run_dir):
    return [json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((pathlib.Path(run_dir) / "review").glob("*.json"))]


def pending(run_dir):
    """Proposals whose review status is still "pending", sorted by proposal_id."""
    store = gate.ReceiptStore(run_dir)
    return sorted((p for p in _proposals(run_dir) if gate.review_status(store, p) == gate.PENDING),
                  key=lambda p: p["proposal_id"])


def _evidence_unchanged(run_dir, proposal):
    path = pathlib.Path(run_dir) / "evidence" / f"{proposal.get('input_id')}.json"
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest() == proposal.get("evidence_sha256")
    except OSError:
        return False


def review(run_dir, proposal_id, input_fn, out):
    """Show one proposal, ask for decision, reason and typed fingerprint; return the saved receipt or None.

    Raises KeyError for an unknown proposal_id.
    """
    matches = [p for p in _proposals(run_dir) if p.get("proposal_id") == proposal_id]
    if not matches:
        raise KeyError(proposal_id)
    proposal = matches[0]
    if not _evidence_unchanged(run_dir, proposal):
        out.write("Refused: the sealed evidence for this proposal is missing or has changed.\n")
        return None
    out.write(gate.render_review(proposal) + "\n")
    decision = input_fn(DECISION_PROMPT).strip().upper()
    if decision not in gate.DECISIONS:
        out.write("No decision recorded.\n")
        return None
    reason = input_fn(REASON_PROMPT).strip()
    typed = input_fn(FINGERPRINT_PROMPT).strip()
    if not typed:
        out.write("No fingerprint typed; no decision recorded.\n")
        return None
    store = gate.ReceiptStore(run_dir)
    try:
        receipt = gate.record_decision(store, proposal, decision, gate.OWNER_ROLE, typed, reason, "human")
    except gate.GateRejected as error:
        out.write(f"Rejected: {error}\nNo decision recorded.\n")
        return None
    out.write(f"Recorded {receipt['decision']} for {proposal_id} at {receipt.get('timestamp')}; "
              f"status {receipt.get('resulting_status')}; receipt {receipt.get('receipt_id')}.\n")
    return receipt


def main(argv=None, input_fn=input, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="python3 -m agent.review_cli",
                                     description="Owner review of pending proposals (APPROVE, REFUSE, DEFER).")
    parser.add_argument("--run-dir", required=True, help="runs/<run_id> directory of a finished run")
    parser.add_argument("--proposal", help="proposal ID to review; omit to list pending proposals")
    args = parser.parse_args(argv)
    if args.proposal is None:
        waiting = pending(args.run_dir)
        out.write(f"{len(waiting)} pending proposal(s)\n")
        for p in waiting:
            out.write(f"  {p['proposal_id']}  {p.get('employer')} | {p.get('posting_title')} | "
                      f"{p.get('classification')} | {'; '.join(p.get('referral_reasons') or [])}\n")
        return 0
    try:
        receipt = review(args.run_dir, args.proposal, input_fn, out)
    except KeyError:
        out.write(f"Unknown proposal: {args.proposal}\n")
        return 2
    return 0 if receipt is not None else 1


if __name__ == "__main__":
    sys.exit(main())
