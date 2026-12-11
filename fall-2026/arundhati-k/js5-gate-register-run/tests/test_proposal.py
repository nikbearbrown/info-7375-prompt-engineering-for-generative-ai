"""Offline tests for the proposal builder. Fixtures are hand-made (SYNTHETIC postings), not board data."""
import gzip
import json
import tempfile
import unittest
from pathlib import Path

from jsagent5 import proposal

GOOD = ("<h3>What you'll need</h3><ul><li>Experience with Java and Spring Boot</li><li>REST APIs and SQL</li>"
        "<li>0-2 years of experience</li></ul><p>Pay: $120,000 - $150,000.</p>")


def gh(i, title, body, loc="New York, NY"):
    return {"id": i, "title": title, "location": {"name": loc}, "absolute_url": f"https://example.test/{i}",
            "content": body.replace("<", "&lt;").replace(">", "&gt;"), "updated_at": "x", "first_published": "y"}


def fixture():
    d = Path(tempfile.mkdtemp())
    stripe = {"jobs": [gh(1, "Software Engineer, New Grad", GOOD),            # keep
                       gh(2, "Account Executive", GOOD),                       # no role word
                       gh(3, "Software Engineer", GOOD, loc="Dublin, Ireland"),  # location
                       gh(4, "Staff Software Engineer", GOOD)]}                # level
    for name, raw in (("stripe", stripe), ("figma", {"jobs": []}), ("notion", {"jobs": []})):
        (d / f"{name}.json.gz").write_bytes(gzip.compress(json.dumps(raw).encode()))
    return d


class Proposal(unittest.TestCase):
    def setUp(self):
        self.p = proposal.build(fixture(), "2099-01-01", seeded=True)

    def test_counts_add_up(self):
        c = self.p["counts"]
        self.assertEqual(c["evaluated"], 4)
        self.assertEqual(c["kept"] + c["skipped"], c["evaluated"])

    def test_kept_set(self):
        self.assertEqual(sorted(i["id"] for i in self.p["items"]), ["stripe:1", "stripe:3"])

    def test_non_us_kept_by_v11_known_behaviour(self):
        """Documents CURRENT behaviour, not a wish: FILTER.md v1.1 rejected rule A (US = bonus, not required), so a
        Dublin posting is kept, ranked below the US one. The JS5 evaluation set must decide whether this embarrasses
        the proposal; this test will change only if APPROVAL.md changes the rule."""
        self.assertEqual(self.p["items"][0]["id"], "stripe:1")
        self.assertEqual(self.p["items"][1]["id"], "stripe:3")

    def test_every_skip_has_a_reason(self):
        self.assertTrue(all(s["reason"] for s in self.p["skipped"]))
        self.assertEqual(len(self.p["skipped"]), 2)

    def test_scope_records_seeded_and_filter_version(self):
        s = self.p["scope"]
        self.assertTrue(s["seeded"])
        self.assertEqual(s["filter_version"], "v1.1")
        self.assertEqual(s["snapshot_date"], "2099-01-01")

    def test_kept_item_carries_named_checks(self):
        names = {e["check"] for e in self.p["items"][0]["evidence"]}
        self.assertIn("C-PAY", names)
        self.assertTrue(names & {"C-SILENT", "C-MENTIONS"})



class WorkplaceWired(unittest.TestCase):
    def test_c_remote_replaced_by_c_workplace(self):
        p = proposal.build(fixture(), "2099-01-01", seeded=True)
        names = {e["check"] for i in p["items"] for e in i["evidence"]}
        self.assertIn("C-WORKPLACE", names)
        self.assertNotIn("C-REMOTE", names)


if __name__ == "__main__":
    unittest.main()
