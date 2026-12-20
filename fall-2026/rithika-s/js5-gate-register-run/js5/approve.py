"""Record the operator's decisions on one proposal: python3 -m js5.approve.

  python3 -m js5.approve --proposal out/js5/proposals/<id>.json \\
      --approver rithika-s --confirm <first 12 hex of the fingerprint> \\
      --approve ID ... --refuse ID=REASON ... --defer ID=REASON ... \\
      --escalate ID=REASON ... [--root DIR]

--confirm must equal the first 12 hex of the fingerprint recomputed from the
proposal file, which shows the approver had that exact proposal open. On a
mismatch, or any malformed argument, nothing is written and the exit code
is 2.

reviewed_ids are the ids given an approve, refuse or escalate decision. A
defer records "not read in this sitting", so it is not counted as reviewed.

Only the approver runs this for real use (APPROVAL.md section 3). Tests and
agents use it only with --root pointing at a temporary folder.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from agent import policy
from js5.gate import check_approval
from js5.proposal import TIME_FORMAT, fingerprint

APPROVALS = Path("out") / "js5" / "approvals"
OWNERS = Path("config") / "owners.json"
REVIEWED_KINDS = ("approve", "refuse", "escalate")


class UsageError(Exception):
    """Bad arguments: exit 2, write nothing."""


def _id(text):
    try:
        return int(text)
    except ValueError:
        raise UsageError(f"not a posting id: {text!r}") from None


def _id_reason(text, kind):
    pid, sep, reason = text.partition("=")
    if not sep or not reason.strip():
        raise UsageError(f"--{kind} needs ID=REASON with a reason, "
                         f"got {text!r}")
    if "\n" in reason:
        raise UsageError(f"--{kind} reason must be one line")
    return _id(pid), reason.strip()


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="python3 -m js5.approve")
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--approver", required=True)
    parser.add_argument("--confirm", required=True)
    for kind in ("approve", "refuse", "defer", "escalate"):
        parser.add_argument(f"--{kind}", nargs="+", action="extend",
                            default=[])
    parser.add_argument("--root", default=str(policy.ROOT))
    return parser.parse_args(argv)


def build_decisions(args):
    decisions = {}

    def add(pid, record):
        if str(pid) in decisions:
            raise UsageError(f"{pid} has more than one decision")
        decisions[str(pid)] = record

    for text in args.approve:
        add(_id(text), {"decision": "approve"})
    for kind in ("refuse", "defer", "escalate"):
        for text in getattr(args, kind):
            pid, reason = _id_reason(text, kind)
            add(pid, {"decision": kind, "reason": reason})
    if not decisions:
        raise UsageError("no decisions given")
    return decisions


def main(argv=None, now=None):
    try:
        args = parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    root = Path(args.root)
    proposal_path = Path(args.proposal)
    if not proposal_path.is_absolute():
        proposal_path = root / proposal_path
    try:
        proposal = json.loads(proposal_path.read_text("utf-8"))
        fp = fingerprint(proposal)
        if args.confirm.lower() != fp[:12]:
            raise UsageError(f"--confirm {args.confirm!r} does not match "
                             "the proposal fingerprint; open the proposal "
                             "file and copy its first 12 hex")
        decisions = build_decisions(args)
        out = root / APPROVALS / f"{fp}.json"
        if out.exists():
            raise UsageError(f"{out} already exists; revoke it rather "
                             "than overwrite")
    except (OSError, ValueError, UsageError) as exc:
        print(f"refused, nothing written: {exc}", file=sys.stderr)
        return 2
    moment = now or datetime.now(timezone.utc)
    record = {
        "fingerprint": fp,
        "approver": args.approver,
        "approved_at": moment.astimezone(timezone.utc).strftime(TIME_FORMAT),
        "decisions": decisions,
        "reviewed_ids": sorted(int(pid) for pid, d in decisions.items()
                               if d["decision"] in REVIEWED_KINDS),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(f"wrote {out}")
    owners = json.loads((root / OWNERS).read_text("utf-8"))
    result = check_approval(record, proposal_path, owners, root, moment)
    print(json.dumps(result, indent=2))
    return 0 if result["counts"] else 1


if __name__ == "__main__":
    sys.exit(main())
