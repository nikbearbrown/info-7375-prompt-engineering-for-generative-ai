"""State: postings read and calls per day (plan Task 8), written before fineprint/state.py existed.

Every board, key, run ID and result path here is SIMULATED. Each test works in its own temporary
folder; nothing touches the project's own state/ folder."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fineprint import state as state_module
from fineprint.state import SCHEMA, State, StateConflict
from jobwatch.errors import StateError

ASHBY_KEY = "https://jobs.ashbyhq.com/simulated/6f1e2d3c-4b5a-4c6d-8e7f-0a1b2c3d4e5f"


def read_args(run_id="R1", label_id="L01"):
    return {"run_id": run_id, "text_sha256": "ab" * 32, "result_path": f"runs/{run_id}/results/{label_id}.json"}


class StateTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve() / "state"
        self.path = self.folder / "fineprint.json"

    def saved(self):
        return json.loads(self.path.read_text(encoding="utf-8"))


class LoadSaveTest(StateTestCase):
    def test_missing_file_is_empty_revision_0(self):
        state = State.load(self.path)
        self.assertEqual(state.revision, 0)
        self.assertIsNone(state.result_for("greenhouse/simulated", "101", "development"))
        self.assertEqual(state.calls_on("2026-12-14"), 0)
        self.assertFalse(self.folder.exists())                  # loading writes nothing

    def test_save_increments_revision(self):
        state = State.load(self.path)
        state.save()
        self.assertEqual(state.revision, 1)
        self.assertEqual(self.saved(), {"schema": SCHEMA, "revision": 1, "read": {}, "calls": {}})
        again = State.load(self.path)
        self.assertEqual(again.revision, 1)
        again.add_calls("2026-12-14", 2)
        again.save()
        again.save()
        self.assertEqual((again.revision, self.saved()["revision"]), (3, 3))
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ["fineprint.json"])   # no temporary file left

    def test_stale_revision_refused(self):
        first, second = State.load(self.path), State.load(self.path)
        first.mark_read("greenhouse/simulated", "101", split="development", **read_args())
        first.save()
        second.add_calls("2026-12-14", 1)
        with self.assertRaises(StateConflict):
            second.save()
        self.assertEqual(self.saved()["revision"], 1)
        self.assertEqual(self.saved()["calls"], {})             # the stale write changed nothing
        third = State.load(self.path)
        os.remove(self.path)
        with self.assertRaises(StateConflict):                  # the file it was loaded from is gone
            third.save()

    def test_damaged_file_is_an_error_not_a_reset(self):
        damaged = ["not json", "[]", json.dumps({"schema": "other", "revision": 1, "read": {}, "calls": {}}),
                   json.dumps({"schema": SCHEMA, "revision": "1", "read": {}, "calls": {}}),
                   json.dumps({"schema": SCHEMA, "revision": -1, "read": {}, "calls": {}}),
                   json.dumps({"schema": SCHEMA, "revision": 1, "read": [], "calls": {}}),
                   json.dumps({"schema": SCHEMA, "revision": 1, "read": {"x": "y"}, "calls": {}}),
                   json.dumps({"schema": SCHEMA, "revision": 1, "read": {}, "calls": {"2026-12-14": -2}}),
                   json.dumps({"schema": SCHEMA, "revision": 1, "read": {}, "calls": {"monday": 2}})]
        self.folder.mkdir()
        for text in damaged:
            with self.subTest(text=text):
                self.path.write_text(text, encoding="utf-8")
                with self.assertRaises(StateError):
                    State.load(self.path)
                self.assertEqual(self.path.read_text(encoding="utf-8"), text)     # never reset

    def test_a_failed_write_leaves_the_file_as_it_was(self):
        state = State.load(self.path)
        state.save()
        before = self.path.read_bytes()
        state.add_calls("2026-12-14", 4)
        with mock.patch.object(state_module.os, "replace", side_effect=OSError("disk full (simulated)")):
            with self.assertRaises(OSError):
                state.save()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ["fineprint.json"])


class ContentTest(StateTestCase):
    def test_a_read_posting_is_remembered_per_split(self):
        state = State.load(self.path)
        state.mark_read("greenhouse/simulated", "101", split="development", **read_args())
        state.mark_read("ashby/simulated", ASHBY_KEY, split="held-out", **read_args("R2", "L02"))
        state.save()
        again = State.load(self.path)
        self.assertEqual(again.result_for("greenhouse/simulated", "101", "development"),
                         {"board": "greenhouse/simulated", "key": "101", "split": "development", **read_args()})
        self.assertIsNone(again.result_for("greenhouse/simulated", "101", "held-out"))
        self.assertIsNone(again.result_for("greenhouse/other", "101", "development"))
        self.assertEqual(again.result_for("ashby/simulated", ASHBY_KEY, "held-out")["result_path"],
                         "runs/R2/results/L02.json")
        self.assertIn(f"ashby/simulated {ASHBY_KEY} held-out", self.saved()["read"])
        for split in ("dev", "", None):
            with self.subTest(split=split):
                with self.assertRaises(ValueError):
                    again.mark_read("greenhouse/simulated", "102", split=split, **read_args())

    def test_calls_counted_per_day(self):
        state = State.load(self.path)
        state.add_calls("2026-12-14", 3)
        state.add_calls("2026-12-14", 2)
        state.add_calls("2026-12-15", 1)
        self.assertEqual([state.calls_on(day) for day in ("2026-12-14", "2026-12-15", "2026-12-16")], [5, 1, 0])
        state.save()
        self.assertEqual(State.load(self.path).calls_on("2026-12-14"), 5)
        self.assertEqual(self.saved()["calls"], {"2026-12-14": 5, "2026-12-15": 1})
        for day, n in (("2026-12-14", -1), ("2026-12-14", 1.5), ("2026-12-14", True), ("14 Dec", 1), ("2026-13-01", 1)):
            with self.subTest(day=day, n=n):
                with self.assertRaises(ValueError):
                    state.add_calls(day, n)


if __name__ == "__main__":
    unittest.main()
