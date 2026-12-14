"""INDEPENDENT verifier for a JS5 approval (APPROVAL.md sections 2 and 3).

Imports only the standard library: nothing from js3, js4, js5 or agent
(test T12 parses this file to enforce that). It re-reads the proposal and
the approval JSON, recomputes the fingerprint with its own code, and checks
predicates 1-5 itself. Predicates 6 and 7 depend on the gate's budget and
pre-screen records and are left to js5.gate.

  python3 checks/verify_approval.py --proposal P.json --approval A.json \\
      [--root DIR] [--now 2026-12-08T12:00:00Z]

Prints PASS or FAIL per predicate. Exit 0 if all five pass, 1 if any fails,
2 if a file cannot be read.
"""

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

HEX64 = re.compile(r"^[0-9a-f]{64}$")


def recompute_fingerprint(proposal):
    body = {k: v for k, v in proposal.items() if k != "fingerprint"}
    data = json.dumps(body, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def parse_utc(text):
    if not isinstance(text, str):
        raise ValueError(f"time {text!r} is not a string")
    moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if moment.tzinfo is None:
        raise ValueError(f"time {text!r} has no timezone")
    return moment


def verify(proposal, approval, owners, root, now):
    """Return [(number, passed, detail)] for predicates 1-5."""
    results = []
    approver = approval.get("approver")
    results.append((1, approver in owners.get("approvers", []),
                    f"approver {approver!r}"))
    recorded = approval.get("fingerprint")
    actual = recompute_fingerprint(proposal)
    results.append((2, recorded == actual,
                    f"recorded {recorded} / recomputed {actual}"))
    try:
        expires = parse_utc(proposal.get("expires_at"))
        results.append((3, now < expires,
                        f"now {now.isoformat()} < expires_at "
                        f"{proposal.get('expires_at')}"))
    except ValueError as exc:
        results.append((3, False, f"expires_at unreadable: {exc}"))
    revoked = [fp for fp in (recorded, actual)
               if isinstance(fp, str) and HEX64.match(fp) and os.path.exists(
                   os.path.join(root, "out", "js5", "revocations",
                                fp + ".json"))]
    results.append((4, not revoked,
                    "revoked" if revoked else "no revocation record"))
    pause = os.path.join(root, owners.get("pause_file", "config/PAUSE"))
    results.append((5, not os.path.exists(pause),
                    "pause file exists" if os.path.exists(pause)
                    else "no pause file"))
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(prog="verify_approval.py")
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--approval", required=True)
    parser.add_argument("--root", default=os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument("--now", help="UTC time to check at (default: now)")
    args = parser.parse_args(argv)
    try:
        with open(args.proposal, encoding="utf-8") as handle:
            proposal = json.load(handle)
        with open(args.approval, encoding="utf-8") as handle:
            approval = json.load(handle)
        with open(os.path.join(args.root, "config", "owners.json"),
                  encoding="utf-8") as handle:
            owners = json.load(handle)
        now = parse_utc(args.now) if args.now else datetime.now(timezone.utc)
    except (OSError, ValueError) as exc:
        print(f"cannot verify: {exc}", file=sys.stderr)
        return 2
    results = verify(proposal, approval, owners, args.root, now)
    for number, passed, detail in results:
        print(f"predicate {number}: {'PASS' if passed else 'FAIL'}  {detail}")
    print("predicates 6-7: not checked here (gate budget and pre-screen)")
    return 0 if all(passed for _, passed, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
