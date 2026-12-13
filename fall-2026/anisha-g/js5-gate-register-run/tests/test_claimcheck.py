"""Review findings #3 and #4, which I judged genuine (packet/09-audit-note.md), and chose to fix (2026-12-14, option C).
The rule is mine, APPROVAL.md §2b: a live check counts only if it is at most 2 hours old. Written BEFORE the fix.
#3: a 'live' claim is CONTRADICTED if its live record is older than 2 hours when the claim is checked.
#4: the claim must state when the jobs were checked ('as_of'), and that time must be the record's time."""
import json, os, tempfile, unittest
from datetime import datetime, timedelta
from pathlib import Path

AT = datetime.fromisoformat("2026-12-14T03:11:16+05:30")


class TestLiveClaimAgeAndTime(unittest.TestCase):
    def setUp(self):
        self.old = os.getcwd(); self.d = tempfile.mkdtemp(); os.chdir(self.d)
        Path("p.json").write_text(json.dumps({"postings": [{"id": "g:s:1"}]}))
        Path("r.json").write_text(json.dumps([{"id": "g:s:1", "result": "live", "http": 200, "at": AT.isoformat()}]))

    def tearDown(self): os.chdir(self.old)

    def claim(self, **kw):
        c = {"id": "C7", "text": "every shortlisted job is live", "kind": "all_live", "proposal": "p.json", "live_records": "r.json",
             "value": True, "as_of": AT.isoformat()}
        c.update(kw); return c

    def verdict(self, c, now):
        from js5 import claimcheck
        return claimcheck.check(c, now=now)[0]

    def test_fresh_record_with_its_time_SUPPORTED(self):
        self.assertEqual(self.verdict(self.claim(), AT + timedelta(minutes=30)), "SUPPORTED")

    def test_3_record_older_than_2_hours_CONTRADICTED(self):
        self.assertEqual(self.verdict(self.claim(), AT + timedelta(hours=3)), "CONTRADICTED")

    def test_4_claim_without_a_time_CONTRADICTED(self):
        c = self.claim(); del c["as_of"]
        self.assertEqual(self.verdict(c, AT + timedelta(minutes=30)), "CONTRADICTED")

    def test_4_claim_with_a_different_time_CONTRADICTED(self):
        c = self.claim(as_of=(AT + timedelta(hours=1)).isoformat())
        self.assertEqual(self.verdict(c, AT + timedelta(minutes=90)), "CONTRADICTED")


if __name__ == "__main__": unittest.main()
