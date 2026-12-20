"""Controlled failure: the dropped/flipped condition word predicted in PROJECT-BRIEF.md §6 (2026-10-14).

Prediction (Mayank, October): "If Claude's claim extraction loses the condition, the checker could PASS a wrong answer."
Independent check (Mayank, D8.5 step 3): "Claude can write before, but the quote it had to copy still says 'after'."

1. TRIGGER (SIMULATED fault, labelled): take the REAL saved Claude reply for the Air Canada-shaped dev draft (DV2) and
   flip its relation 'after' -> 'before', exactly the extraction error §6 predicts. Nothing else changes.
2. SHOW THE DANGER: the policy checker alone, given the faulty claim, says PASS.
3. CAUGHT: the full loop (coverage check + checker) HOLDs it, with the coverage reason.
4. RECOVERY: the answer sits in the review queue of runs/<stamp>-controlled-failure/. A person reviews it with the
   commands printed at the end (show, then reject or edit). Nothing was sent.
Usage: python3 -I scripts/controlled_failure.py
"""
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from source_check import checker, loop  # noqa: E402
from source_check.store import Store  # noqa: E402

DRAFT = "You can apply for the bereavement fare after your trip is over."     # DV2, dev case


def real_reply():
    for p in sorted((ROOT / "fixtures/claude_live").glob("*.json")):
        rec = json.loads(p.read_text())
        if rec["draft"] == DRAFT:
            return rec, p.name
    sys.exit("no saved LIVE reply for DV2 under the current contract")


def main():
    rec, fname = real_reply()
    reply = json.loads(rec["reply"])
    faulty = json.loads(rec["reply"])
    for c in faulty["claims"]:
        if c["relation"] == "after":
            c["relation"] = "before"                       # the §6 fault
    now = datetime.now(timezone.utc).replace(microsecond=0)
    stamp = now.strftime("%Y-%m-%dT%H-%M-%SZ")
    root = ROOT / "runs" / f"{stamp}-controlled-failure"
    (root / "data").mkdir(parents=True)
    (root / "config").mkdir()
    for f in ("data/policies.json", "data/tickets.json", "config/reviewers.json", "config/operators.json", "config/run.json"):
        shutil.copy(ROOT / f, root / f)
    out = [f"# Controlled failure run {stamp} (Claude Code). Fault is SIMULATED; the base reply is REAL.",
           f"real Claude reply: fixtures/claude_live/{fname} (requested {rec['requested_at']})",
           f"real claims:   {json.dumps(reply['claims'])}",
           f"faulty claims: {json.dumps(faulty['claims'])}   <- relation flipped after->before (§6)", ""]
    tickets = json.loads((ROOT / "data/tickets.json").read_text())
    bare = [{k: c[k] for k in checker.CLAIM_FIELDS} for c in faulty["claims"]]
    alone = checker.check_answer(bare, json.loads((ROOT / "data/policies.json").read_text()), tickets["DV2"],
                                 now.date().isoformat())
    out.append(f"2. policy checker ALONE on the faulty claim: {alone.verdict} {alone.reasons}")
    store = Store(root)
    store.add_inbox({"ticket_id": "DV2", "draft": DRAFT})
    r = loop.run(store, lambda d: json.dumps(faulty), now, budget=1)
    res = r["results"][0]
    out.append(f"3. full system (coverage check + checker): {res['verdict']}")
    out += [f"     - {x}" for x in res["reasons"]]
    sent = list(store.outbox.glob("*.json"))
    out.append(f"   outbox after the run: {len(sent)} message(s)")
    out += ["", "4. RECOVERY, for a person to do (Mayank as sup-mayank):",
            f"   python3 sourcecheck.py --root runs/{root.name} show DV2",
            f"   python3 sourcecheck.py --root runs/{root.name} decide DV2 reject --as sup-mayank --code <code> --reason \"...\"",
            f"   python3 sourcecheck.py --root runs/{root.name} outbox"]
    text = "\n".join(out)
    print(text)
    (ROOT / "evidence" / f"{stamp}-controlled-failure.txt").write_text(text + "\n")
    ok = alone.verdict == checker.PASS and res["verdict"] == checker.HOLD and not sent
    print("\nRESULT:", "predicted failure reproduced and caught" if ok else "UNEXPECTED, see above")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
