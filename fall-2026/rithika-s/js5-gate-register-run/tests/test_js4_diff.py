"""js4.diff over states produced by real js4.run executions (fakes only)."""

import unittest

from agent.policy import PolicyRefusal
from js4.diff import DiffError, diff, run_diff
from tests.js4_fixtures import job
from tests.test_js4_run import RunCase


class DiffTests(RunCase):

    def make_states(self):
        raw = self.seed([job(1), job(2), job(3)])
        self.run_seeded(raw)                                   # v1
        self.run_live([job(1), job(4)], no_claude=True)        # v2
        self.run_live([job(1), job(2), job(4)], no_claude=True)  # v3

    def test_seeded_vs_live_archived_vs_current(self):
        self.make_states()
        path, d = run_diff(1, 2, self.root)
        self.assertEqual(d["new"], ["4"])
        self.assertEqual(d["gone"], ["2", "3"])
        self.assertEqual(d["reappeared"], [])
        text = (self.root / path).read_text()
        self.assertIn("seeded", path.name)
        self.assertIn("SEEDED", text)
        self.assertIn("source: run", text)
        self.assertIn("live, raw SHA-256", text)

    def test_reappeared_and_current_version(self):
        self.make_states()
        path, d = run_diff(2, 3, self.root)
        self.assertEqual(d, {"new": [], "gone": [], "reappeared": ["2"],
                             "missing_from_b": []})
        self.assertIn("(current)", (self.root / path).read_text())

    def test_unknown_and_same_version_refused(self):
        self.make_states()
        with self.assertRaises(DiffError):
            run_diff(1, 9, self.root)
        with self.assertRaises(DiffError):
            run_diff(2, 2, self.root)

    def test_reversed_order_warns(self):
        self.make_states()
        path, _ = run_diff(3, 1, self.root)
        self.assertIn("Warning: A was not fetched before B",
                      (self.root / path).read_text())

    def test_diff_file_is_write_once(self):
        self.make_states()
        run_diff(1, 2, self.root)
        with self.assertRaises(PolicyRefusal):
            run_diff(1, 2, self.root)

    def test_pure_diff_flags_dropped_postings(self):
        a = {"postings": {"1": {"status": "listed"}, "2": {"status": "gone"}}}
        b = {"postings": {"1": {"status": "listed"}}}
        self.assertEqual(diff(a, b)["missing_from_b"], ["2"])


if __name__ == "__main__":
    unittest.main()
