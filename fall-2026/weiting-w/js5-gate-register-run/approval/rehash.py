"""The independent check, run on its own.

failure/PREDICTION.md section 4 names this as the check that should catch a change the
field-list fingerprint cannot see. It is independent in the ways that matter: it never
reads the field list, never parses the JSON, and is the only check whose answer can
disagree with P4.

It is also deliberately over-sensitive. Re-serialising the proposal with a different
indent changes nothing about the proposal and still breaks it. For a gate that is the
right direction to be wrong in, and the gate reports P4 and P5 separately so a reader
can tell a content change (both digests move) from a re-serialisation (only the byte
digest moves).

Run:  python3 -m approval.rehash
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROPOSAL = ROOT / "proposal" / "proposal.json"
APPROVAL = ROOT / "approval" / "approval.json"


def main() -> int:
    if not PROPOSAL.exists():
        print(f"no proposal at {PROPOSAL}")
        return 2
    if not APPROVAL.exists():
        print(f"no approval record at {APPROVAL}")
        return 2

    raw = PROPOSAL.read_bytes()
    now = hashlib.sha256(raw).hexdigest()
    claimed = json.loads(APPROVAL.read_text()).get("proposal_bytes_sha256")

    print(f"proposal file : {PROPOSAL.relative_to(ROOT)}  ({len(raw)} bytes)")
    print(f"recorded      : {claimed}")
    print(f"recomputed    : {now}")

    if now == claimed:
        print("MATCH - the approved bytes and the bytes on disk are the same")
        return 0

    print("MISMATCH - the proposal has changed since it was approved")
    print()
    print("This check does not know which field changed, and that is not a defect: "
          "not reading fields is the reason it cannot inherit the field list's blind "
          "spot. Compare P4 in `python3 -m approval.gate --check` to tell a content "
          "change from a re-serialisation.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
