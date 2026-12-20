"""Write an approval record: the person supplies the decision, this computes the digests.

The split matters. A person cannot compute SHA-256 by hand, so a tool has to bind the
decision to the proposal. What the tool must never do is supply the decision, so there
is no default: `--decision` is required and must be one of the four words APPROVAL.md
§4 defines.

The record is written. It is not thereby in force: `approval/gate.py` evaluates P1–P8
against it afterwards, and this tool has no way to make the gate pass.

Run:  python3 -m tools.approve --decision approve --reason "..."
Writes: approval/approval.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from approval import fingerprint as fp  # noqa: E402
from approval import gate  # noqa: E402

PROPOSAL = ROOT / "proposal" / "proposal.json"
APPROVAL = ROOT / "approval" / "approval.json"


def _next_id() -> str:
    """A-0001, A-0002, ... counted from the append-only spent log plus any record
    already on disk, so a second approval cannot reuse the first one's id and
    accidentally trip or dodge P7."""
    used = set()
    if gate.SPENT.exists():
        for line in gate.SPENT.read_text().splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("approval_id"):
                used.add(row["approval_id"])
    if APPROVAL.exists():
        try:
            used.add(json.loads(APPROVAL.read_text()).get("approval_id"))
        except json.JSONDecodeError:
            pass
    n = 1
    while f"A-{n:04d}" in used:
        n += 1
    return f"A-{n:04d}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="record a human decision")
    parser.add_argument("--decision", required=True, choices=gate.DECISIONS,
                        help="one of the four words; there is no default")
    # No default. A read-only review on 2026-12-13 (finding 6) pointed out that a
    # default of the one name on the allow-list means P2 is satisfied with nobody
    # ever typing a name -- which is weaker even than the weak fact APPROVAL.md
    # section 2.2 claims for it. Required now, so the claim "a name on the list was
    # typed" is at least true.
    parser.add_argument("--approver", required=True,
                        help="the approver's name, typed. There is no default")
    parser.add_argument("--reason", required=True,
                        help="why, in the approver's own words")
    parser.add_argument("--recheck-after", default=None,
                        help="required for defer: when it may be presented again")
    parser.add_argument("--escalate-to", default=None,
                        help="required for escalate: who it goes to")
    args = parser.parse_args(argv)

    if args.decision == "defer" and not args.recheck_after:
        parser.error("--decision defer needs --recheck-after")
    if args.decision == "escalate" and not args.escalate_to:
        parser.error("--decision escalate needs --escalate-to")

    if not PROPOSAL.exists():
        sys.exit(f"no proposal at {PROPOSAL}; run python3 -m proposal.build first")

    proposal = json.loads(PROPOSAL.read_text())
    items = proposal["items"]
    record = {
        "approval_id": _next_id(),
        "approver": args.approver,
        "decision": args.decision,
        "reason": args.reason,
        "approved_at": dt.datetime.now(dt.timezone.utc)
                         .replace(microsecond=0).isoformat(),
        "proposal_fingerprint": fp.fingerprint(items, proposal),
        "proposal_bytes_sha256": fp.bytes_digest(PROPOSAL),
        "fingerprint_version": fp.FINGERPRINT_VERSION,
        "items_at_approval": len(items),
        "what_this_is_not": (
            "Not authentication. The gate checks that a name on approvers.txt was "
            "typed, which is weaker than checking who typed it. APPROVAL.md §2.2."
        ),
    }
    if args.recheck_after:
        record["recheck_after"] = args.recheck_after
    if args.escalate_to:
        record["escalate_to"] = args.escalate_to

    APPROVAL.write_text(json.dumps(record, indent=2, ensure_ascii=True) + "\n")
    print(f"wrote {APPROVAL.relative_to(ROOT)}")
    print(f"  {record['approval_id']}  decision={args.decision!r}  "
          f"approver={args.approver!r}")
    print(f"  fingerprint {fp.short(record['proposal_fingerprint'])}  "
          f"bytes {fp.short(record['proposal_bytes_sha256'])}")
    print()
    print("This record is written, not in force. Run:")
    print("  python3 -m approval.gate --check")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
