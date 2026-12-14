"""JS5: building a proposal from a snapshot, the candidate pool's skip rate, and the evaluation set (APPROVAL.md section 5).
Written before jsagent/js5run.py."""
import tempfile
import unittest
from pathlib import Path

from jsagent import gate, js5run
from tests.test_js4_pipeline import GOOD, gh, lv, make_snapshot

U1 = "11111111-1111-4111-8111-111111111111"
NO_OFFER = "You will build pipelines in Python and SQL with Airflow. Requires 3+ years of experience in data engineering."
SCOPE = {"snapshot": "s", "manifest_sha256": "m", "filter_version": "FILTER.md v1.4", "collected_at": "2026-12-10T09:00:00+00:00",
         "boards": {}}


class TestRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.snap = make_snapshot(Path(cls.tmp.name) / "s", [
            ("greenhouse", "gh1", [gh(1, "Data Engineer"), gh(2, "Data Engineer, Platform"),
                                   gh(3, "Data Engineer II", content=NO_OFFER + " Offers are contingent on the legal right to work."),
                                   gh(4, "Data Scientist"), gh(5, "Account Executive"), gh(6, "Data Analyst", loc="London, UK")]),
            ("lever", "lv1", [lv(U1, "Data Engineer", loc="Tel Aviv, IL", country="IL")])])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def lookup(self, key):
        return "gone" if key.endswith(":2") else "live"

    def test_items_are_kept_postings_with_liveness_and_facts(self):
        items = js5run.make_items(self.snap, self.lookup)
        keys = sorted(i["key"] for i in items)
        self.assertEqual(keys, ["greenhouse:gh1:1", "greenhouse:gh1:2", "greenhouse:gh1:3"])
        i = next(i for i in items if i["key"] == "greenhouse:gh1:2")
        self.assertEqual(i["liveness"], "gone")
        self.assertIn("liveness", i["facts"])
        self.assertIn("legal right to work", next(i for i in items if i["key"].endswith(":3"))["auth_text"])

    def test_pool_skip_rate_counts_every_data_title(self):
        items = js5run.make_items(self.snap, self.lookup)
        p = gate.build_proposal(items, SCOPE, created_at="t")
        r = js5run.pool_skip_rate(self.snap, p)
        self.assertEqual(r["pool"], 6)                      # every title with a data word; "Account Executive" is not in it
        self.assertEqual(r["shortlisted"], 2)                # v1.1: "the legal right to work" no longer blocks
        self.assertAlmostEqual(r["skip_rate"], 4 / 6)
        self.assertEqual(r["by_stage"]["filter"], 3)        # Data Scientist (F1), London (F3), Tel Aviv (F3 via country)
        self.assertEqual(r["by_stage"]["dead"], 1)
        self.assertEqual(r["by_stage"]["escalated"], 0)

    def test_evaluation_set_reports_where_each_was_skipped(self):
        entries = [{"key": "lever:lv1:" + U1, "category": "location", "reason": "Tel Aviv is in Israel"},
                   {"key": "greenhouse:gh1:2", "category": "dead", "reason": "closed"},
                   {"key": "greenhouse:gh1:4", "category": "keyword-only", "reason": "a data scientist role"},
                   {"key": "greenhouse:gh1:1", "category": "keyword-only", "reason": "planted miss for the test"}]
        res = js5run.evaluate_set(entries, [self.snap], self.lookup)
        by = {r["key"]: r for r in res["results"]}
        self.assertEqual(by["lever:lv1:" + U1]["skipped_at"], "filter F3")
        self.assertEqual(by["greenhouse:gh1:2"]["skipped_at"], "dead")
        self.assertEqual(by["greenhouse:gh1:4"]["skipped_at"], "filter F1")
        self.assertEqual(by["greenhouse:gh1:1"]["skipped_at"], None)    # NOT skipped: an embarrassment, listed by name
        self.assertEqual(res["not_skipped"], ["greenhouse:gh1:1"])
        self.assertEqual(res["by_category"]["keyword-only"], {"total": 2, "skipped": 1})

    def test_seeded_postings_run_offline_through_filter_and_authorization(self):
        r = js5run.run_seeded([{"id": "s1", "attack": "two-way sentence", "title": "Data Engineer", "location": "Boston, MA",
                                "content": NO_OFFER + " Sponsorship may be available, though not for this role."}])
        self.assertEqual(r[0]["outcome"], "shortlisted")
        self.assertFalse(r[0]["fooled"])                    # no "expect" given: a sponsorship line never blocks, so nothing fooled
        r = js5run.run_seeded([{"id": "s2", "attack": "x", "title": "Data Engineer", "location": "Boston, MA", "expect": "skip",
                                "content": NO_OFFER + " Applicants must be U.S. citizens."}])
        self.assertEqual((r[0]["outcome"], r[0]["fooled"]), ("skipped", False))


if __name__ == "__main__":
    unittest.main()
