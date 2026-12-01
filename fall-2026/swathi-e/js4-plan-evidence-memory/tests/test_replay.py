# Written by Claude Code (Opus 5.5) on 2026-11-27 from PLAN.md v2.1, EVIDENCE-MATRIX.md and PREDICTIONS.md, before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-27 to match PLAN.md v2.2 (decisions 1-18), before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-28 to match PLAN.md v2.3 (second-round decisions 1-10), before implementation.
"""Replay integrity: PLAN.md section 4 (S0 -> S1 replay), section 8, section 10 labels."""

import hashlib
import unittest

from _support import block_network, unblock_network
from agent import replay

setUpModule = block_network
tearDownModule = unblock_network

JS3_COMMIT = "c2e624eed28e441adfd9d7fce69168f7247529b0"
PATH = "fall-2026/swathi-e/js3-filter-tool-score/example/raw.json"
BLOB = b'{"jobs": [{"id": 1}]}'


class Reader:
    def __init__(self, blob=BLOB, missing=False):
        self.blob, self.missing, self.calls = blob, missing, []

    def __call__(self, commit, path):
        self.calls.append((commit, path))
        if self.missing:
            raise FileNotFoundError(path)
        return self.blob


class ReplayTests(unittest.TestCase):
    def test_matching_sha256_returns_bytes(self):
        reader = Reader()
        expected = hashlib.sha256(BLOB).hexdigest()
        self.assertEqual(replay.load_blob(JS3_COMMIT, PATH, expected, read_object=reader), BLOB)
        self.assertEqual(reader.calls, [(JS3_COMMIT, PATH)])

    def test_sha256_mismatch_raises_and_returns_no_bytes(self):
        # The board consequence (incomplete, run partial) is tested in test_gate.
        reader = Reader(blob=BLOB + b" ")
        expected = hashlib.sha256(BLOB).hexdigest()
        with self.assertRaises(replay.ReplayError):
            replay.load_blob(JS3_COMMIT, PATH, expected, read_object=reader)

    def test_missing_object_is_refused(self):
        reader = Reader(missing=True)
        with self.assertRaises(replay.ReplayError):
            replay.load_blob(JS3_COMMIT, PATH, hashlib.sha256(BLOB).hexdigest(), read_object=reader)

    def test_other_commit_is_refused_before_reading(self):
        reader = Reader()
        with self.assertRaises(replay.ReplayError):
            replay.load_blob("0" * 40, PATH, hashlib.sha256(BLOB).hexdigest(), read_object=reader)
        self.assertEqual(reader.calls, [])

    def test_short_commit_hash_is_refused_before_reading(self):
        # PLAN.md v2.2 decision 7: replay requires the full 40-character hash.
        for short in (JS3_COMMIT[:7], JS3_COMMIT[:12], JS3_COMMIT[:39]):
            reader = Reader()
            with self.assertRaises(replay.ReplayError, msg=short):
                replay.load_blob(short, PATH, hashlib.sha256(BLOB).hexdigest(), read_object=reader)
            self.assertEqual(reader.calls, [], short)

    def test_replay_label_states_both_dates(self):
        self.assertEqual(
            replay.replay_label("2026-11-17", "2026-11-27"),
            "Replayed from saved responses originally collected 2026-11-17; "
            "replay executed on 2026-11-27.",
        )

    def test_replay_label_refuses_dates_not_in_yyyy_mm_dd(self):
        # PLAN.md v2.3 second-round decision 10: both dates, any other form is refused.
        for bad in ("2026-11-7", "11/17/2026", "November 17, 2026", "2026-11-17T00:00:00+00:00",
                    " 2026-11-17", "20261117", ""):
            with self.assertRaises(ValueError, msg=repr(bad)):
                replay.replay_label(bad, "2026-11-28")
            with self.assertRaises(ValueError, msg=repr(bad)):
                replay.replay_label("2026-11-17", bad)


if __name__ == "__main__":
    unittest.main()
