"""The human's command: record a yes or a no for one batch (APPROVAL.md section 2).

This is not agent code. The agent's Policy cannot write approvals/ (tests/test_js5.py);
only this command, run by a person at the keyboard, appends to approvals/approvals.jsonl.

    python3 -m agent.approve out/<run> --batch 1 --approver atharva
        prints every item of the batch, asks for each "reviewed? [y/N]", then asks you to type
        the first 12 characters of the batch fingerprint and approve/reject.
    python3 -m agent.approve --revoke <fingerprint>          # the yes stops counting
    python3 -m agent.approve out/<run> --batch 1 --approver demo --simulated --yes-all --decision approve
        demos only: writes "simulated": true, which the gate refuses without --accept-simulated.

Nothing checks that the person typing is who --approver says (SIGNOFF.md > Not checked).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

APPROVALS = Path("approvals/approvals.jsonl")
REVOKES = Path("approvals/revocations.jsonl")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def append(path: Path, row: dict, file=None) -> None:
    path = file or path
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m agent.approve")
    ap.add_argument("run", nargs="?")
    ap.add_argument("--batch", type=int, default=1)
    ap.add_argument("--proposal")
    ap.add_argument("--approver")
    ap.add_argument("--decision", choices=["approve", "reject"])
    ap.add_argument("--note", default="")
    ap.add_argument("--revoke")
    ap.add_argument("--simulated", action="store_true")
    ap.add_argument("--yes-all", action="store_true", help="with --simulated only: mark every item reviewed")
    ap.add_argument("--at", help="with --simulated only: override the approval time")
    ap.add_argument("--file", help="with --simulated only: write to this approvals file instead")
    a = ap.parse_args(argv)

    if a.revoke:
        append(REVOKES, {"fingerprint": a.revoke, "at": now(), "by": a.approver or "unknown", "note": a.note})
        print(f"revoked {a.revoke[:12]}")
        return 0
    if (a.yes_all or a.at or a.file) and not a.simulated:
        raise SystemExit("--yes-all, --at and --file are for simulated (demo) approvals only")

    run = Path(a.run)
    prop = json.loads(Path(a.proposal or run / "proposal.json").read_text())
    b = prop["batches"][a.batch - 1]
    from agent.propose import rebuild_items
    raw = rebuild_items(run, b["uids"])
    items = {u: raw[u][0] for u in raw}           # v1.2: show what the raw files say
    stored = {i["uid"]: i for i in prop["items"]}
    differ = [u for u in b["uids"] if stored.get(u) != items.get(u)]
    if differ:
        raise SystemExit(f"the proposal's copy of {differ} differs from the raw files; rebuild the proposal")
    print(f"Proposal {prop['scope']['run_id']} batch {b['n']} of {len(prop['batches'])}: {len(b['uids'])} items")
    print(f"Scope: boards {prop['scope']['boards']}, captured {prop['scope']['captured_at']}, expires {prop['expires_at']}")
    print(f"Fingerprint: {b['fingerprint']}\n")
    reviewed = []
    for u in b["uids"]:
        it = items[u]
        pay = "; ".join(f"${t['min']:,}-${t['max']:,} ({t['label'][:40]})" for t in (it["pay"] or {}).get("tiers", [])) or "not stated"
        print(f"- {u}\n    {it['title']} | {it['location']} | live in run: {it['live']} | sponsorship: {it['sponsorship']}"
              f"\n    pay: {pay}\n    {it['url']}")
        if a.yes_all:
            reviewed.append(u)
        elif input("    reviewed? [y/N] ").strip().lower() == "y":
            reviewed.append(u)
    if a.simulated:
        decision = a.decision or "approve"
    else:
        typed = input("\nType the first 12 characters of the fingerprint to confirm you mean this batch: ").strip()
        if typed != b["fingerprint"][:12]:
            raise SystemExit("fingerprint not confirmed; nothing recorded")
        decision = a.decision or ("approve" if input("approve or reject? ").strip() == "approve" else "reject")
    row = {"fingerprint": b["fingerprint"], "batch": b["n"],
           "scope": {"run_id": prop["scope"]["run_id"], "boards": prop["scope"]["boards"]},
           "approver": a.approver, "decision": decision, "reviewed": reviewed, "at": a.at or now(),
           "simulated": bool(a.simulated), "note": a.note}
    append(APPROVALS, row, Path(a.file) if a.file else None)
    print(f"\nrecorded: {decision} by {a.approver} for {b['fingerprint'][:12]} ({len(reviewed)}/{len(b['uids'])} reviewed)"
          + (" [SIMULATED]" if a.simulated else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
