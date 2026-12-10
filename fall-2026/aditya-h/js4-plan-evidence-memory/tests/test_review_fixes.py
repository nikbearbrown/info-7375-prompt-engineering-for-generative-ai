"""Tests from the TA-style review of JS4 (2026-12-06), written before the fixes."""
import json
import pathlib
import tempfile
import unittest

import checks

P = {"key": "greenhouse/stripe", "id": "greenhouse/stripe:1", "title": "PM", "location_name": "SF, NY, US - Remote",
     "us_office": True, "text": "You will own billing."}


class LookupGaps(unittest.TestCase):
    def test_remote_not_stated_also_looks_at_location_field(self):
        self.assertEqual(checks.not_stated(P, "remote")["status"], "fail")

    def test_unable_to_sponsor_counts_as_a_sponsorship_statement(self):
        for t in ("We are unable to sponsor at this time.", "We are not able to sponsor employment visas.",
                  "This role does not offer sponsorship."):
            with self.subTest(t=t):
                self.assertEqual(checks.not_stated(dict(P, text=t), "sponsorship")["status"], "fail")


class IndependentRecount(unittest.TestCase):
    """new/gone recomputed from the saved memory snapshot + saved raw file, by code that shares nothing with diff.assess."""

    def test_recount_from_sources(self):
        import recount
        with tempfile.TemporaryDirectory() as d:
            raw = pathlib.Path(d) / "greenhouse__stripe.json"
            raw.write_text(json.dumps({"jobs": [{"id": 1, "title": "a"}, {"id": 3, "title": "b"}]}))
            snap = {"postings": {"greenhouse/stripe:1": {"status": "live"}, "greenhouse/stripe:2": {"status": "live"}}}
            r = recount.board_counts("greenhouse/stripe", snap, raw)
            self.assertEqual((r["new"], r["gone"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
