#!/usr/bin/env python3
"""Source Check command line. Standard library only; Python 3.10+.

  python3 sourcecheck.py load data/dev_inbox.json          put drafts in the inbox
  python3 sourcecheck.py run --budget N --replay DIR        process the inbox with saved Claude replies (offline)
  python3 sourcecheck.py run --budget N --live              process with live `claude -p` (needs Claude Code)
  python3 sourcecheck.py queue                              list held answers
  python3 sourcecheck.py show T1                            the reviewer's screen, with its confirm code
  python3 sourcecheck.py decide T1 approve --as sup-ana --code XXXXXXXXXXXX --reason "..."
                                     (actions: approve | reject | defer | edit --text "new draft")
  python3 sourcecheck.py release D-...                      send an approved answer (rechecks everything)
  python3 sourcecheck.py sweep                              fallback for anything held 24 hours
  python3 sourcecheck.py restart --as sup-mayank --rule-fired "..." --looked-at "..." --cause "..." --changed "..." --why-safe "..."
  python3 sourcecheck.py outbox | log
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from source_check import extract_claude, gate, loop  # noqa: E402
from source_check.store import Store, valid_ticket_id  # noqa: E402


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Source Check: hold support-bot answers that the policy doesn't back.")
    ap.add_argument("--root", default=str(ROOT), help="project root holding data/, config/ and state/")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("load"); p.add_argument("file")
    p = sub.add_parser("run"); p.add_argument("--budget", type=int, help="answers this run (default: config/run.json)")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--replay", help="folder of saved LIVE Claude replies (offline, labelled REPLAYED)")
    g.add_argument("--live", action="store_true", help="call claude -p now and save each reply")
    sub.add_parser("queue")
    p = sub.add_parser("show"); p.add_argument("ticket")
    p = sub.add_parser("decide"); p.add_argument("ticket"); p.add_argument("action", choices=gate.ACTIONS)
    p.add_argument("--as", dest="reviewer", required=True); p.add_argument("--code", required=True)
    p.add_argument("--reason"); p.add_argument("--text")
    p = sub.add_parser("release"); p.add_argument("decision_id")
    sub.add_parser("sweep")
    p = sub.add_parser("restart"); p.add_argument("--as", dest="person", required=True)
    for f in ("rule-fired", "looked-at", "cause", "changed", "why-safe"):
        p.add_argument(f"--{f}", required=True)
    sub.add_parser("outbox"); sub.add_parser("log")
    a = ap.parse_args(argv)
    store = Store(a.root)

    if a.cmd == "load":
        items = json.loads(Path(a.file).read_text())
        if not isinstance(items, list):
            raise ValueError("load refused: the file must hold a list of {ticket_id, draft} items")
        bad = [it.get("ticket_id") if isinstance(it, dict) else it for it in items if not isinstance(it, dict)
               or not valid_ticket_id(it.get("ticket_id")) or not isinstance(it.get("draft"), str)]
        if bad:                       # D14 #1: refused, and nothing half-loaded
            raise ValueError(f"load refused, nothing loaded: items with a bad ticket id or no draft: {bad!r} "
                             f"(ids may only contain letters, digits and hyphens)")
        for it in items:
            store.add_inbox({"ticket_id": it["ticket_id"], "draft": it["draft"]})
        print(f"loaded {len(items)} drafts into the inbox")
    elif a.cmd == "run":
        if a.live:
            save = store.root / "fixtures" / "claude_live"
            extract = extract_claude.Extractor(save_dir=save)
            print(f"LIVE: calling claude -p; replies saved to {save}")
        else:
            extract = extract_claude.replay(Path(a.replay))
            print(f"REPLAYED: saved Claude replies from {a.replay} (no network)")
        r = loop.run(store, extract, now(), budget=a.budget)
        print(f"claude calls: {r.get('claude_calls', 0)}, reported cost: ${r.get('usd', 0.0):.4f}")
        for x in r["results"]:
            print(f"  {x['ticket_id']:>6}  {x['verdict']:<4}  " + ("; ".join(x["reasons"]) if x["reasons"] else ""))
        print(f"processed {r['processed']}, stopped by: {r['stopped_by']}")
    elif a.cmd == "queue":
        for e in store.queue_entries():
            if e["status"] in Store.OPEN:
                print(f"  {e['ticket_id']:>6}  {e['status']:<9} held {e['held_at']}  {e['last_note']}")
        print(f"{store.open_queue_count()} open")
    elif a.cmd == "show":
        print(gate.render(gate.review_view(store, a.ticket, now())))
    elif a.cmd == "decide":
        d = gate.decide(store, a.ticket, a.action, a.reviewer, a.reason, now(), code=a.code, new_text=a.text)
        print(json.dumps(d, indent=2))
        if a.action == "approve":
            print(f"\nnext: python3 sourcecheck.py release {d['decision_id']}   (within 1 hour)")
    elif a.cmd == "release":
        print(json.dumps(gate.release(store, a.decision_id, now()), indent=2))
    elif a.cmd == "sweep":
        print("swept:", gate.sweep(store, now()))
    elif a.cmd == "restart":
        note = {k: getattr(a, k) for k in loop.NOTE_FIELDS}
        loop.restart(store, a.person, note, now()); print("restarted")
    elif a.cmd == "outbox":
        for f in sorted(store.outbox.glob("*.json")):
            m = json.loads(f.read_text())
            print(f"  {m['sent_at']}  {m['ticket_id']:>6}  [{m['authority']['kind']}]  {m['text']}")
    elif a.cmd == "log":
        for e in store.read_log():
            print(json.dumps(e, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (gate.GateError, PermissionError, ValueError) as e:
        sys.exit(f"refused: {e}")
