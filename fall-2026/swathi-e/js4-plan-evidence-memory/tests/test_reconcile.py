# Written by Claude Code (Opus 5.5) on 2026-11-27 from PLAN.md v2.1, EVIDENCE-MATRIX.md and PREDICTIONS.md, before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-27 to match PLAN.md v2.2 (decisions 1-18), before implementation.
"""K4 reconciliation from raw bytes: PLAN.md section 4 (S3 reconcile, S7 -> STOP), sections 8,
10, 11; EVIDENCE-MATRIX.md C2, C7; PREDICTIONS.md P10."""

import unittest

from _support import block_network, load_fixture, raw_bytes, unblock_network
from agent import gate
from agent.checks import reconcile

setUpModule = block_network
tearDownModule = unblock_network


def gh(ids):
    return raw_bytes({"jobs": [{"id": i, "title": f"Role {i}"} for i in ids]})


class CountTests(unittest.TestCase):
    def test_counts_and_ids_from_greenhouse_raw(self):
        raw = gh([1000001, 1000002, 1000003])
        self.assertEqual(reconcile.count_postings(raw, "greenhouse"), 3)
        self.assertEqual(reconcile.extract_ids(raw, "greenhouse"), {"1000001", "1000002", "1000003"})

    def test_counts_and_ids_from_ashby_raw(self):
        raw = raw_bytes({"jobs": [{"id": "a-1"}, {"id": "a-2"}]})
        self.assertEqual(reconcile.count_postings(raw, "ashby"), 2)
        self.assertEqual(reconcile.extract_ids(raw, "ashby"), {"a-1", "a-2"})

    def test_matching_summary_passes(self):
        result = reconcile.reconcile_counts({"b": gh([1000001, 1000002])}, {"b": "greenhouse"}, {"b": 2})
        self.assertEqual(result["result"], "passed")
        self.assertEqual(result["mismatches"], [])

    def test_planted_42_versus_99_is_claim_check_failure(self):
        fx = load_fixture("planted_summary_42_vs_99.json")
        self.assertEqual(fx["label"], "PLANTED")
        board = fx["board"]
        result = reconcile.reconcile_counts({board: raw_bytes(fx["raw"])},
                                            {board: fx["provider"]}, fx["summary"])
        self.assertEqual(result["result"], "failed")
        self.assertEqual(result["mismatches"], [{"board": board, "summary": 99, "recomputed": 42}])

    def test_planted_failure_is_reported_and_run_continues(self):
        fx = load_fixture("planted_summary_42_vs_99.json")
        board = fx["board"]
        result = reconcile.reconcile_counts({board: raw_bytes(fx["raw"])},
                                            {board: fx["provider"]}, fx["summary"])
        self.assertIn(result, gate.unresolved_claims([result]))
        self.assertEqual(gate.run_status({board: "complete"}, [result])["status"], "complete")


class SetDiffTests(unittest.TestCase):
    def test_diff_recomputed_from_raw(self):
        diff = reconcile.set_diff(gh([1, 2, 3]), gh([2, 3, 4]), "greenhouse", "complete", "complete")
        self.assertTrue(diff["compared"])
        self.assertEqual(diff["both"], {"2", "3"})
        self.assertEqual(diff["new"], {"4"})
        self.assertEqual(diff["first_only"], {"1"})

    def test_board_not_complete_on_both_dates_is_not_compared(self):
        for s1, s2 in (("complete", "incomplete"), ("suspect", "complete")):
            diff = reconcile.set_diff(gh([1, 2]), gh([]), "greenhouse", s1, s2)
            self.assertFalse(diff["compared"])
            self.assertTrue(diff["reason"])
            self.assertNotIn("first_only", diff)

    def test_memory_diff_disagreeing_with_raw_fails(self):
        recomputed = {"compared": True, "both": {"2"}, "new": {"3"}, "first_only": {"1"}}
        same = {"both": {"2"}, "new": {"3"}, "first_only": {"1"}}
        wrong = {"both": {"2"}, "new": {"3"}, "first_only": {"1", "4"}}
        self.assertEqual(reconcile.compare_diff(same, recomputed)["result"], "passed")
        self.assertEqual(reconcile.compare_diff(wrong, recomputed)["result"], "failed")


if __name__ == "__main__":
    unittest.main()
