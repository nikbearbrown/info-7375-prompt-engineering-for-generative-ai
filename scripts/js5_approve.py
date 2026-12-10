"""JS5: record a decision on a proposal (APPROVAL.md section 3, condition 2). Only in an interactive terminal: it shows the review
items, asks for the decision and, to approve, the first 8 characters of the fingerprint. Every decision is appended to approvals.jsonl.

    /usr/bin/python3 -B scripts/js5_approve.py --proposal out/<run>/proposal.json --approvals approvals.jsonl
    /usr/bin/python3 -B scripts/js5_approve.py ... --resolve <posting key>      # record the answer to an escalation
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import pause  # noqa: E402
from jsagent import gate  # noqa: E402


def main():
    pause.refuse_if_paused(ROOT)
    ap = argparse.ArgumentParser()
    ap.add_argument("--proposal", required=True)
    ap.add_argument("--approvals", required=True)
    ap.add_argument("--resolve")
    a = ap.parse_args()
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("refused: approvals are entered only in an interactive terminal (APPROVAL.md section 3)")
        sys.exit(2)
    p = json.loads(Path(a.proposal).read_text())
    fp = gate.fingerprint(p)
    s = p["scope"]
    print(f"\nPROPOSAL {fp}\n  snapshot {s['snapshot']} (collected {s['collected_at']}), {s['filter_version']}")
    print(f"  boards: {', '.join(f'{b} ({o})' for b, o in s['boards'].items())}\n")
    if a.resolve:
        e = next((x for x in p.get("escalated", []) if x["key"] == a.resolve), None)
        if not e:
            sys.exit(f"{a.resolve} is not escalated in this proposal")
        print(f"ESCALATED  {e['title']} ({e['location']})\n  \"{e['quote']}\"\n  {e['ask']}\n")
        answer = input("What did you find out (one line)? ").strip()
        ok = input("Does this make the posting OK for Evan? [yes/no]: ").strip().lower()
        rec = {"decision": "resolve", "key": a.resolve, "answer": answer, "ok": ok == "yes"}
    else:
        print(f"REVIEW ({len(p['review'])} of {len(p['shortlist'])}; attention budget {p['budget']}):")
        items = {i["key"]: i for i in p["shortlist"]}
        for n, k in enumerate(p["review"], 1):
            i = items[k]
            print(f"  {n:2}. {i['title']} | {i['location']} | score {i['score']}\n      {i['url']}")
            for f, v in (i.get("facts") or {}).items():
                print(f"      {f}: {v}")
            q = (i.get("authorization") or {}).get("quote")
            if q:
                print(f"      authorization: \"{q[:160]}\"")
        print(f"\n  waiting for the next review: {len(p['next_review'])}; escalated: {len(p['escalated'])}; "
              f"skipped: {len(p['skipped'])}; deferred: {len(p.get('deferred', []))}")
        for e in p["escalated"]:
            print(f"  ESCALATED: {e['title']}: \"{e['quote'][:120]}\"")
        decision = input("\nDecision [approve / refuse / defer / revoke]: ").strip().lower()
        if decision not in ("approve", "refuse", "defer", "revoke"):
            sys.exit("no decision recorded")
        if decision == "approve" and input(f"Type the first 8 characters of the fingerprint to confirm: ").strip() != fp[:8]:
            sys.exit("the fingerprint does not match; nothing recorded")
        rec = {"decision": decision, "reviewed": p["review"]}
    name = input("Your name: ").strip()
    note = input("Note (optional): ").strip()
    rec.update(fingerprint=fp, approver=name, at=datetime.now(timezone.utc).isoformat(timespec="seconds"), interactive=True, note=note)
    with open(a.approvals, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    print(f"recorded: {rec['decision']} by {name} for {fp[:12]}…")


if __name__ == "__main__":
    main()
