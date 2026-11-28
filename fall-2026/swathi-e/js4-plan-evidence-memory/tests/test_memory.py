# Written by Claude Code (Opus 5.5) on 2026-11-27 from PLAN.md v2.1, EVIDENCE-MATRIX.md and PREDICTIONS.md, before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-27 to match PLAN.md v2.2 (decisions 1-18), before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-28 to match PLAN.md v2.3 (second-round decisions 1-10), before implementation.
"""Versioned memory: PLAN.md section 3 (first version before any write), section 4 (S3 -> S4,
S4 -> S5, S5 -> S6), sections 6, 8; PREDICTIONS.md P12.

The two-worker interleaving / lost-update scenario is deliberately not here; it follows
PREMORTEM.md (PLAN.md section 12)."""

import datetime
import hashlib
import json
import pathlib
import tempfile
import unittest

from _support import block_network, unblock_network
from agent import memory

setUpModule = block_network
tearDownModule = unblock_network

LISTED = "Listed in the latest complete board response."
NOT_OBSERVED = "Not observed this run (board incomplete or suspect)."
PREVIOUSLY_LISTED = ("Previously listed; not present in the latest complete board response. "
                     "Current availability not verified.")


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def board(status, ids, day="2026-11-17"):
    return {"status": status, "ids": ids, "source_ref": f"seeded:{day}", "observed_on": day}


class StoreTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state_dir = pathlib.Path(self.tmp.name) / "state"
        self.state_dir.mkdir()
        self.store = memory.VersionedStore(self.state_dir)

    def tearDown(self):
        self.tmp.cleanup()

    def seed_day1(self):
        """Initialize, then commit a Day-1 run where both boards are complete."""
        current = self.store.initialize("run-0")
        proposal = memory.prepare_proposal(
            current, {"b1": board("complete", ["1", "2"]), "b2": board("complete", ["3", "4"])}, [], "run-1")
        self.store.commit(proposal, "greenhouse-watcher", "run-1")
        return self.store.read()


class VersionTests(StoreTestCase):
    def test_initialize_creates_version_1(self):
        # PLAN.md v2.2 decision 16.
        current = self.store.initialize("run-0")
        self.assertEqual(current["version"], 1)
        self.assertEqual(current["sha256"], sha(self.store.state_path))
        self.assertEqual([e["version"] for e in self.store.history()], [1])

    def test_write_before_initialize_is_refused(self):
        with self.assertRaises(memory.UninitializedError):
            self.store.commit({"expected_version": 0, "changes": [], "not_observed": []}, "w", "run-1")

    def test_successful_commit_increments_version_and_records_sha256(self):
        current = self.store.initialize("run-0")
        proposal = memory.prepare_proposal(current, {"b1": board("complete", ["1"])}, [], "run-1")
        result = self.store.commit(proposal, "greenhouse-watcher", "run-1")
        self.assertEqual(result["version"], current["version"] + 1)
        self.assertEqual(result["sha256"], sha(self.store.state_path))
        self.assertEqual(self.store.history()[-1]["version"], result["version"])

    def test_stale_write_is_rejected_and_state_unchanged(self):
        before = self.seed_day1()
        stale = memory.prepare_proposal(
            {**before, "version": before["version"] - 1}, {"b1": board("complete", ["1"])}, [], "run-2")
        state_sha = sha(self.store.state_path)
        history_bytes = pathlib.Path(self.store.history_path).read_bytes()
        with self.assertRaises(memory.StaleWriteError) as ctx:
            self.store.commit(stale, "ashby-watcher", "run-2")
        expected = {"expected_version": before["version"] - 1, "actual_version": before["version"],
                    "worker": "ashby-watcher", "run_id": "run-2"}
        self.assertEqual({k: ctx.exception.record[k] for k in expected}, expected)
        self.assertTrue(ctx.exception.record["timestamp"].endswith("+00:00"))  # v2.3 second-round decision 4
        self.assertEqual(sha(self.store.state_path), state_sha)
        self.assertEqual(pathlib.Path(self.store.history_path).read_bytes(), history_bytes)

    def test_stale_write_appends_exactly_one_rejection_line(self):
        # PLAN.md v2.2 decision 16: raise AND append to state/rejections.jsonl.
        before = self.seed_day1()
        stale = memory.prepare_proposal(
            {**before, "version": before["version"] - 1}, {"b1": board("complete", ["1"])}, [], "run-2")
        state_sha = sha(self.store.state_path)
        rejections = self.state_dir / "rejections.jsonl"
        with self.assertRaises(memory.StaleWriteError):
            self.store.commit(stale, "ashby-watcher", "run-2")
        lines = rejections.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        record = json.loads(lines[0])
        self.assertEqual(set(record), {"expected_version", "actual_version", "worker", "run_id", "timestamp"})
        self.assertEqual(record["expected_version"], before["version"] - 1)
        self.assertEqual(record["actual_version"], before["version"])
        self.assertEqual(record["worker"], "ashby-watcher")
        self.assertEqual(record["run_id"], "run-2")
        # PLAN.md v2.2 decision 5: ISO 8601 with a UTC offset.
        self.assertIsNotNone(datetime.datetime.fromisoformat(record["timestamp"]).utcoffset())
        # PLAN.md v2.3 second-round decision 4: timestamps the agent writes end in "+00:00".
        self.assertTrue(record["timestamp"].endswith("+00:00"), record["timestamp"])
        self.assertEqual(sha(self.store.state_path), state_sha)

    def test_same_proposal_cannot_be_committed_twice(self):
        current = self.store.initialize("run-0")
        proposal = memory.prepare_proposal(current, {"b1": board("complete", ["1"])}, [], "run-1")
        self.store.commit(proposal, "greenhouse-watcher", "run-1")
        with self.assertRaises(memory.StaleWriteError):
            self.store.commit(proposal, "greenhouse-watcher", "run-1")
        lines = (self.state_dir / "rejections.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)

    def test_history_is_append_only(self):
        current = self.seed_day1()
        before = pathlib.Path(self.store.history_path).read_bytes()
        entries_before = self.store.history()
        proposal = memory.prepare_proposal(current, {"b1": board("complete", ["1", "2"], "2026-11-19")},
                                           [], "run-2")
        self.store.commit(proposal, "greenhouse-watcher", "run-2")
        after = pathlib.Path(self.store.history_path).read_bytes()
        self.assertTrue(after.startswith(before))
        self.assertEqual(self.store.history()[:len(entries_before)], entries_before)
        versions = [e["version"] for e in self.store.history()]
        self.assertEqual(versions, list(range(versions[0], versions[0] + len(versions))))

    def test_invalid_schema_is_refused(self):
        self.store.initialize("run-0")
        pathlib.Path(self.store.state_path).write_text('{"not": "a state"}', encoding="utf-8")
        with self.assertRaises(memory.SchemaError):
            self.store.read()


class ProposalTests(StoreTestCase):
    def test_proposal_records_expected_version_and_board_statuses(self):
        current = self.seed_day1()
        proposal = memory.prepare_proposal(
            current, {"b1": board("complete", ["1"], "2026-11-19"), "b2": board("suspect", ["3"], "2026-11-19")},
            [], "run-2")
        self.assertEqual(proposal["expected_version"], current["version"])
        self.assertEqual(proposal["board_statuses"], {"b1": "complete", "b2": "suspect"})

    def test_incomplete_or_suspect_board_changes_no_availability(self):
        current = self.seed_day1()
        for status in ("incomplete", "suspect"):
            proposal = memory.prepare_proposal(
                current, {"b1": board("complete", ["1", "2"], "2026-11-19"), "b2": board(status, [], "2026-11-19")},
                [], "run-2")
            self.assertEqual([c for c in proposal["changes"] if c["board"] == "b2"], [], status)
            not_observed = {n["posting_id"]: n["phrase"] for n in proposal["not_observed"] if n["board"] == "b2"}
            self.assertEqual(not_observed, {"3": NOT_OBSERVED, "4": NOT_OBSERVED}, status)

    def test_complete_board_uses_exact_availability_phrases(self):
        current = self.seed_day1()
        proposal = memory.prepare_proposal(
            current, {"b1": board("complete", ["2", "5"], "2026-11-19"), "b2": board("complete", ["3", "4"], "2026-11-19")},
            [], "run-2")
        b1 = {c["posting_id"]: c for c in proposal["changes"] if c["board"] == "b1"}
        self.assertEqual(b1["1"]["availability"], PREVIOUSLY_LISTED)
        self.assertEqual(b1["2"]["availability"], LISTED)
        self.assertEqual(b1["5"]["availability"], LISTED)
        self.assertTrue(b1["5"]["new"])
        self.assertFalse(b1["2"]["new"])
        for change in proposal["changes"]:
            self.assertTrue(change["source_ref"])

    def test_no_new_results_on_incomplete_board(self):
        current = self.seed_day1()
        proposal = memory.prepare_proposal(current, {"b2": board("incomplete", ["3", "9"], "2026-11-19")}, [], "run-2")
        self.assertFalse(any(c.get("new") for c in proposal["changes"]))

    def test_greenhouse_ids_given_as_int_are_stored_as_strings(self):
        # PLAN.md v2.3 second-round decision 9: integer and string forms are the same ID;
        # memory stores strings.
        current = self.seed_day1()
        proposal = memory.prepare_proposal(
            current, {"b1": board("complete", [2, 5], "2026-11-19")}, [], "run-2")
        b1 = {c["posting_id"]: c for c in proposal["changes"] if c["board"] == "b1"}
        self.assertEqual(set(b1), {"1", "2", "5"})
        self.assertFalse(b1["2"]["new"])
        self.assertTrue(b1["5"]["new"])
        self.assertEqual(b1["1"]["availability"], PREVIOUSLY_LISTED)
        for change in proposal["changes"]:
            self.assertIsInstance(change["posting_id"], str)

    def test_failed_or_insufficient_check_is_never_verified(self):
        current = self.seed_day1()
        checks = [
            {"board": "b1", "posting_id": "1", "check": "K2", "result": "failed"},
            {"board": "b1", "posting_id": "2", "check": "K3", "result": "insufficient"},
        ]
        proposal = memory.prepare_proposal(current, {"b1": board("complete", ["1", "2"], "2026-11-19")},
                                           checks, "run-2")
        b1 = {c["posting_id"]: c for c in proposal["changes"] if c["board"] == "b1"}
        self.assertEqual(b1["1"]["verification"]["K2"], "failed")
        self.assertEqual(b1["2"]["verification"]["K3"], "insufficient")


if __name__ == "__main__":
    unittest.main()
