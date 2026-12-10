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


class TestSeededReleaseIsLabeled(unittest.TestCase):
    """Review finding C2: a release from a SEEDED proposal must say so at the top."""

    def test_seeded_label(self):
        import js5_gate
        p = {"scope": {"snapshot": "s", "filter_version": "v"}, "escalated": [], "next_review": [], "budget": 10,
             "SEEDED": "recovery from the SEEDED stale-approval trigger",
             "shortlist": [{"key": "k1", "title": "t", "location": "l", "score": 1, "url": "u"}]}
        md = js5_gate.release_markdown(p, {"fingerprint": "f" * 64, "released": ["k1"]}, "at")
        self.assertIn("**SEEDED:** recovery from the SEEDED stale-approval trigger", md.splitlines()[2])


if __name__ == "__main__":
    unittest.main()
