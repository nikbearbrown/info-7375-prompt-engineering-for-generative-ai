"""The evaluation set's rules (APPROVAL.md section 6): my labels first, the skip rate as measured,
escalations and deferrals never counted as skips. SYNTHETIC cases in a temporary folder; no request."""
import csv
import json
import unittest

import helpers as H
import evaluation_set as E
import reuse

MODS = reuse.js4()


class Evaluation(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, _ = H.make_root()
        (self.root / "evaluation").mkdir()
        cases = [{"case_id": f"S{n:02d}", "label": "SYNTHETIC", "kind": k, "key": f"anthropic:{j['id']}", "job": j,
                  "liveness": {"listed": True}, "title_untrusted": j["title"]} for n, (k, j) in enumerate(E.SYNTHETIC, 1)]
        cases.append({"case_id": "D01", "label": "SYNTHETIC", "kind": "dead", "key": "anthropic:1", "liveness": {"listed": False, "lookup_status": 404},
                      "title_untrusted": "gone"})
        (self.root / "evaluation" / "cases.json").write_text(json.dumps({"cases": cases}))
        self.cases = cases

    def tearDown(self):
        self.tmp.cleanup()

    def write_labels(self, labels):
        with open(self.root / "evaluation" / "expected.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["case_id", "expected"])
            for c in self.cases:
                w.writerow([c["case_id"], labels.get(c["case_id"], "")])

    def test_refuses_until_every_case_has_my_label(self):
        self.write_labels({"S01": "skip"})
        with self.assertRaises(ValueError):
            E.run(self.root, MODS)

    def test_skip_rate_counts_only_skips_and_lists_disagreements(self):
        self.write_labels({"S01": "skip", "S02": "skip", "S03": "skip", "S04": "propose", "S05": "propose", "S06": "escalate", "D01": "skip"})
        r = E.run(self.root, MODS)
        self.assertEqual(r["evaluated"], 7)
        self.assertEqual(r["skipped"] + r["escalated"] + r["proposed"], 7)
        self.assertEqual(r["skip_rate"], round(r["skipped"] / 7, 4))
        self.assertGreaterEqual(r["escalated"], 1)                     # S03 "unable to sponsor" is escalated, not skipped
        self.assertIn("S03", [d["case_id"] for d in r["disagreements"]])  # this test's label says skip: the disagreement is reported

    def test_a_dead_case_is_skipped_as_confirmed_gone(self):
        got, why = E.outcome(self.cases[-1], MODS, None, self.root)
        self.assertEqual((got, why), ("skip", "confirmed gone (404 lookup)"))


if __name__ == "__main__":
    unittest.main()
