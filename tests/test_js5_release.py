"""JS5: the released shortlist shows each posting's sponsorship status (APPROVAL.md v1.1: sponsorship is information I want to see).
Written before the change to scripts/js5_gate.py."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


class TestReleaseTable(unittest.TestCase):
    def test_release_table_has_a_sponsorship_column(self):
        import js5_gate
        p = {"scope": {"snapshot": "s", "filter_version": "v"}, "escalated": [], "next_review": [], "budget": 10,
             "shortlist": [{"key": "k1", "title": "Data Engineer", "location": "Boston, MA", "score": 50, "url": "u",
                            "authorization": {"sponsorship": "offered", "quote": "We sponsor H-1B visas."}}]}
        md = js5_gate.release_markdown(p, {"fingerprint": "f" * 64, "released": ["k1"]}, "2026-12-10T00:00:00+00:00")
        self.assertIn("| Sponsorship |", md)
        self.assertIn("| offered |", md)


if __name__ == "__main__":
    unittest.main()
