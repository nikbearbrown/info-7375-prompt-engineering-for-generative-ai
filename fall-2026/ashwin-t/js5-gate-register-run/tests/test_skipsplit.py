"""Filter skips and gate skips counted apart (agent5/skipsplit.py) on a SEEDED fixture run. No network."""
import io
import json
import unittest
from contextlib import redirect_stdout

from agent5 import skipsplit
from tests import test_gate
from tests.helpers import KEEP_CONTENT, job, standard_jobs

RESTRICTED = KEEP_CONTENT + "<p>We are unable to sponsor visas for this role.</p>"


class SkipSplit(unittest.TestCase):
    G = test_gate.Gate
    setUp, tearDown, make, show = G.setUp, G.tearDown, G.make, G.show

    def test_counts_filter_and_gate_apart_and_sweeps_every_posting(self):
        k0, h = standard_jobs()
        k = k0 + [job(8001, "Software Engineer", RESTRICTED)]        # kept by the filter, refused by the gate (F3)
        h = h + [job(9001, "Data Analyst", "<p>Spreadsheets. Unable to sponsor.</p>")]   # filter rejects it anyway
        self.make("s-seeded", k, h)
        with redirect_stdout(io.StringIO()):
            self.show("s-seeded")
        r = skipsplit.split(self.root, "s-seeded")
        self.assertEqual(r["evaluated"], 23)
        self.assertEqual(r["filter"], {"kept": 2, "skipped": 21, "skipped_by_first_reason": r["filter"]["skipped_by_first_reason"]})
        self.assertEqual(r["gate_on_kept"]["outcomes"], {"approvable": 1, "refuse": 1, "deferred": 0})
        self.assertEqual(r["combined"]["skipped_by_gate"], 1)
        self.assertEqual(r["combined"]["skipped"], 22)
        f3 = r["sweep_all_postings"]["refuse: explicit sponsorship restriction (F3)"]
        self.assertEqual((f3["count"], f3["of_which_filter_kept"]), (2, 1))

    def test_writes_once_and_refuses_to_overwrite(self):
        self.make("s-seeded")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(skipsplit.run_split(self.root, "s-seeded"), 0)
            self.assertEqual(skipsplit.run_split(self.root, "s-seeded"), 2)
        self.assertTrue((self.root / "evidence/skip-split-s-seeded.md").exists())


if __name__ == "__main__":
    unittest.main()
