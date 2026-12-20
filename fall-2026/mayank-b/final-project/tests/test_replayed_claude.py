"""REPLAYED, not live: runs the dev inbox through the loop using the real `claude -p` replies saved on
2026-12-20 (fixtures/claude_live/, each with its requested_at time). No network. Dev cases were written by
Claude Code (data/DEV-CASES-PROVENANCE.txt); they are not the held-out set."""
from __future__ import annotations

import json
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tests.helpers import make_root

from source_check import extract_claude, loop
from source_check.store import Store

ROOT = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 12, 20, 15, 0, tzinfo=timezone.utc)


class ReplayedDevRun(unittest.TestCase):
    def test_dev_inbox_verdicts_match_expectations(self):
        root = make_root(policies=json.loads((ROOT / "data/policies.json").read_text()),
                         tickets=json.loads((ROOT / "data/tickets.json").read_text()))
        store = Store(root)
        cases = json.loads((ROOT / "data/dev_inbox.json").read_text())
        for c in cases:
            store.add_inbox({"ticket_id": c["ticket_id"], "draft": c["draft"]})
        r = loop.run(store, extract_claude.replay(ROOT / "fixtures/claude_live"), NOW, budget=20)
        got = {x["ticket_id"]: x["verdict"] for x in r["results"]}
        self.assertEqual(got, {c["ticket_id"]: c["expect"] for c in cases})
        self.assertEqual(r["stopped_by"], "inbox empty")

    def test_every_saved_reply_meets_the_contract(self):
        for p in sorted((ROOT / "fixtures/claude_live").glob("*.json")):
            rec = json.loads(p.read_text())
            claims, why = loop.parse_extraction(rec["reply"])
            self.assertIsNotNone(claims, f"{p.name}: {why}")
            for c in claims:
                self.assertIn(c["source_quote"], rec["draft"], p.name)


if __name__ == "__main__":
    unittest.main()
