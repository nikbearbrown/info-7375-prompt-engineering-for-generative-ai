# Written by Claude Code (Opus 5.5) on 2026-11-27 from PLAN.md v2.1, EVIDENCE-MATRIX.md and PREDICTIONS.md, before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-27 to match PLAN.md v2.2 (decisions 1-18), before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-28 to match PLAN.md v2.3 (second-round decisions 1-10), before implementation.
"""Completeness gate G1 and run status: PLAN.md section 4 (S1 -> G1, G1 -> S2, S7 -> STOP),
section 8; EVIDENCE-MATRIX.md C8; PREDICTIONS.md P10 (run continues)."""

import hashlib
import unittest

from _support import block_network, load_fixture, raw_bytes, unblock_network
from agent import gate

setUpModule = block_network
tearDownModule = unblock_network


def jobs(n):
    return raw_bytes({"jobs": [{"id": 1000000 + i, "title": f"Role {i}"} for i in range(n)]})


class BoardStatusTests(unittest.TestCase):
    def test_live_200_with_postings_is_complete_and_hash_recorded(self):
        raw = jobs(3)
        result = gate.board_status("live", {"http_status": 200}, raw, "greenhouse", None)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["count"], 3)
        self.assertEqual(result["raw_sha256"], hashlib.sha256(raw).hexdigest())

    def test_replay_hash_match_is_complete(self):
        result = gate.board_status("replay", {"hash_match": True}, jobs(2), "ashby", 2)
        self.assertEqual(result["status"], "complete")

    def test_live_non_200_is_incomplete(self):
        result = gate.board_status("live", {"http_status": 503}, jobs(3), "greenhouse", None)
        self.assertEqual(result["status"], "incomplete")

    def test_replay_hash_mismatch_is_incomplete_integrity_and_data_not_used(self):
        # PLAN.md v2.2 decision 6: recorded "incomplete (integrity: hash mismatch)".
        result = gate.board_status("replay", {"hash_match": False}, jobs(3), "greenhouse", None)
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["reason"], "integrity: hash mismatch")
        self.assertEqual(f'{result["status"]} ({result["reason"]})', "incomplete (integrity: hash mismatch)")
        self.assertIsNone(result["count"])

    def test_parse_failure_is_incomplete(self):
        result = gate.board_status("live", {"http_status": 200}, b"<html>not json", "greenhouse", None)
        self.assertEqual(result["status"], "incomplete")

    def test_zero_postings_fixture_is_incomplete(self):
        fx = load_fixture("board_zero_postings.json")
        result = gate.board_status(fx["mode"], fx["fetch_meta"], raw_bytes(fx["raw"]),
                                   fx["provider"], fx["previous_complete_count"])
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["count"], 0)

    def test_forty_percent_fixture_is_suspect(self):
        fx = load_fixture("board_drop_40pct.json")
        result = gate.board_status(fx["mode"], fx["fetch_meta"], raw_bytes(fx["raw"]),
                                   fx["provider"], fx["previous_complete_count"])
        self.assertEqual(result["status"], "suspect")
        self.assertEqual(result["count"], 40)

    def test_exactly_fifty_percent_is_complete(self):
        result = gate.board_status("live", {"http_status": 200}, jobs(5), "greenhouse", 10)
        self.assertEqual(result["status"], "complete")

    def test_just_below_fifty_percent_is_suspect(self):
        result = gate.board_status("live", {"http_status": 200}, jobs(49), "greenhouse", 100)
        self.assertEqual(result["status"], "suspect")

    def test_count_comes_from_raw_not_metadata(self):
        meta = {"http_status": 200, "count": 99}
        result = gate.board_status("live", meta, jobs(3), "greenhouse", None)
        self.assertEqual(result["count"], 3)

    def test_refused_listing_is_incomplete_with_recorded_reason(self):
        # PLAN.md v2.3 second-round decisions 5 and 6: a refused listing is recorded and makes
        # its board incomplete; no response exists, so there is no count or hash.
        for reason in ("not run (budget)", "not run (time limit)"):
            result = gate.board_status("live", {"not_run": reason}, None, "greenhouse", 12)
            self.assertEqual(result["status"], "incomplete", reason)
            self.assertEqual(result["reason"], reason)
            self.assertIsNone(result["count"], reason)
            self.assertIsNone(result["raw_sha256"], reason)

    def test_only_complete_boards_may_change_availability(self):
        self.assertTrue(gate.availability_may_change("complete"))
        self.assertFalse(gate.availability_may_change("incomplete"))
        self.assertFalse(gate.availability_may_change("suspect"))


class RunStatusTests(unittest.TestCase):
    """PLAN.md v2.2 decisions 6 and 8 (section 8 run statuses)."""

    def test_all_complete_is_complete(self):
        self.assertEqual(gate.run_status({"a": "complete", "b": "complete"})["status"], "complete")

    def test_one_incomplete_or_suspect_board_makes_run_partial(self):
        self.assertEqual(gate.run_status({"a": "complete", "b": "incomplete"})["status"], "partial")
        self.assertEqual(gate.run_status({"a": "complete", "b": "suspect"})["status"], "partial")

    def test_replayed_board_hash_mismatch_makes_run_partial_not_refused(self):
        mismatch = gate.board_status("replay", {"hash_match": False}, jobs(3), "greenhouse", None)
        statuses = {"a": "complete", "b": mismatch["status"]}
        self.assertEqual(gate.run_status(statuses)["status"], "partial")

    def test_integrity_failure_before_any_board_makes_run_refused(self):
        for reason in ("S0 setup: budget file missing",
                       "terms-of-use gate not passed",
                       "invalid state schema",
                       "write outside approved directories"):
            result = gate.run_status({}, integrity_failure=reason)
            self.assertEqual(result["status"], "refused", reason)
            self.assertEqual(result["integrity_failure"], reason)

    def test_budget_or_time_refused_board_makes_run_partial_not_failed(self):
        # PLAN.md v2.3 second-round decision 5: budget and time refusals are not run errors.
        refused = gate.board_status("live", {"not_run": "not run (budget)"}, None, "greenhouse", 12)
        result = gate.run_status({"a": "complete", "b": refused["status"]})
        self.assertEqual(result["status"], "partial")
        self.assertIsNone(result["error"])

    def test_write_outside_approved_dirs_after_boards_processed_makes_run_failed(self):
        # PLAN.md v2.3 second-round decision 5: refused before any board -> "refused";
        # after boards were processed -> "failed", with the reason recorded.
        reason = "write outside approved directories: agent/x.py"
        before = gate.run_status({}, integrity_failure=reason)
        self.assertEqual(before["status"], "refused")
        for boards in ({"a": "complete"}, {"a": "complete", "b": "incomplete"}):
            after = gate.run_status(boards, integrity_failure=reason)
            self.assertEqual(after["status"], "failed", boards)
            self.assertEqual(after["integrity_failure"], reason)

    def test_claim_check_failures_only_leave_run_complete(self):
        # P10: a failed reconciliation is recorded; the run is not refused.
        checks = [{"check": "K4", "board": "planted-board", "result": "failed"},
                  {"check": "K2", "posting_id": "1", "result": "failed"},
                  {"check": "K3", "posting_id": "2", "result": "insufficient"}]
        result = gate.run_status({"planted-board": "complete"}, checks)
        self.assertEqual(result["status"], "complete")

    def test_unexpected_error_makes_run_failed_and_records_error(self):
        for boards in ({"a": "complete"}, {"a": "complete", "b": "incomplete"}):
            result = gate.run_status(boards, error="RuntimeError: unexpected parser state")
            self.assertEqual(result["status"], "failed", boards)
            self.assertEqual(result["error"], "RuntimeError: unexpected parser state")

    def test_unresolved_claims_lists_failed_and_insufficient_only(self):
        results = [
            {"check": "K2", "posting_id": "1", "result": "passed"},
            {"check": "K2", "posting_id": "2", "result": "failed"},
            {"check": "K3", "posting_id": "3", "result": "insufficient"},
            {"check": "K4", "board": "planted-board", "result": "failed"},
        ]
        unresolved = gate.unresolved_claims(results)
        self.assertEqual(unresolved, results[1:])


if __name__ == "__main__":
    unittest.main()
