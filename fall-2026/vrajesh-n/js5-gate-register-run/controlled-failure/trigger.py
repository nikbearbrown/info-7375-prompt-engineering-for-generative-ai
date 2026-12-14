"""Trigger the failure predicted in controlled-failure/PREDICTION.md and record what the independent check did.

    python controlled-failure/trigger.py controlled-failure/failure-record.txt

SEEDED INPUT: the proposal is built from the saved 2026-11-01 snapshot and stamped with today's date as if it were fresh.
STAND-IN APPROVAL: approval records below are created by a script call, not by Vrajesh at a terminal. No real approval was given.
LIVE CHECK: the lookups at gate time are real GET requests (allow-list, redirects refused, at most 10).
"""
import copy
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gate import approval, proposal, recheck  # noqa: E402

ME = "Vrajesh Mathurbhai Nasit"
OUT = []


def say(s=""):
    OUT.append(s)
    print(s)


def table(p, rc):
    for it in p["items"]:
        r = rc.get(proposal.item_key(it), {})
        say(f"  {it['board']:24} #{it['id']:38} {r.get('status', '?'):14} http={r.get('http')}  {it['title'][:48]}")


def main(out):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    today = now.strftime("%Y-%m-%d")
    say(f"Controlled failure, run {now.isoformat()}. SEEDED proposal input (2026-11-01 snapshot, stamped as fresh). STAND-IN approvals. LIVE lookups.")
    say("")
    built = proposal.build(ROOT, "2026-11-01", now)
    p, rep = built["proposal"], built["report"]
    say(f"1. Stale proposal: evaluated {rep['evaluated']}, kept {rep['kept']}, shortlist {len(p['items'])}, fingerprint {proposal.fingerprint(p)[:16]}")
    rec = approval.approve(ROOT, p, ME, now)
    say(f"2. Approval record (STAND-IN, written by this script): approver {rec['approver']!r}, covers fingerprint {rec['fingerprint'][:16]}")
    rc = recheck.recheck(ROOT, p["items"], day=today)
    say("3. Gate-time live recheck (the independent check):")
    table(p, rc)
    d = approval.decide(ROOT, p, rec, rc, now)
    gone = [k for k, r in rc.items() if r["status"] == "gone"]
    say(f"4. Gate answer: {d['answer']}")
    for r in d["reasons"]:
        say(f"   - {r}")
    say(f"   dead postings found: {len(gone)} of {len(p['items'])} (predicted 2 to 4)")
    caught = d["answer"] == "REFUSED" and len(gone) > 0
    say(f"   independent check caught the failure: {caught}")
    if not gone:
        say("   NO dead posting was found in this sample: the failure did not occur and nothing is planted.")
    say("")
    if gone:
        keep = [i for i in p["items"] if proposal.item_key(i) not in gone and rc[proposal.item_key(i)]["status"] == "live"]
        p2 = copy.deepcopy(p)
        p2["items"] = keep
        say(f"5. Recovery (proposed by Claude, NOT yet reviewed by Vrajesh): new proposal without the {len(gone)} dead and any not-rechecked items; "
            f"{len(keep)} items, fingerprint {proposal.fingerprint(p2)[:16]}")
        d_old = approval.decide(ROOT, p2, rec, rc, now)
        say(f"   the OLD approval against the new proposal: {d_old['answer']} ({d_old['reasons'][0] if d_old['reasons'] else ''})")
        rec2 = approval.approve(ROOT, p2, ME, now)
        rc2 = recheck.recheck(ROOT, p2["items"], day=today)
        d2 = approval.decide(ROOT, p2, rec2, rc2, now)
        say(f"   a NEW (stand-in) approval + a fresh live recheck of the {len(keep)} remaining items: {d2['answer']}")
        for r in d2["reasons"]:
            say(f"   - {r}")
    # the stand-in approval files are artifacts of this experiment, not approvals: move them out of approvals/
    src = ROOT / "approvals"
    if src.exists():
        dst = ROOT / "controlled-failure" / "standin-approvals"
        dst.mkdir(exist_ok=True)
        for f in src.glob("*.json"):
            shutil.move(str(f), dst / f.name)
        shutil.rmtree(src, ignore_errors=True)
    Path(out).write_text("\n".join(OUT) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
