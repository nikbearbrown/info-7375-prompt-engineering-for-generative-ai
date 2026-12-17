# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 3 and 8.8 and
# packet/ACTION-SURFACE.md section 2, before agent/state.py is adapted from JS4 agent/memory.py (commit 07bf7f9a).
"""Versioned run state: compare-and-swap writes, append-only history, persistence across reopen (resume).

Interface these tests expect from agent/state.py:

    state.SCHEMA                  "final-project-run-state/1"
    state.StateError              base class; SchemaError, UninitializedError, StaleWriteError subclass it
    state.StaleWriteError(record) .record = {"expected_version", "actual_version", "run_id", "timestamp"}
    state.RunState(run_dir)       files run_dir/state/run-state.json, history.jsonl, rejections.jsonl
        .initialize(run_id, mode, inputs_sha256, dataset_sha256) -> read(); StateError if already initialized
        .read() -> {"version", "sha256", "state"}
        .commit(expected_version, updates) -> {"version", "sha256"}
            updates may set only "status", "processed", "usage", "stop_reason"; anything else is a SchemaError
            and nothing is written. A stale expected_version appends one line to rejections.jsonl, raises
            StaleWriteError and leaves the state file and history unchanged.
        .history() -> history entries, oldest first
    state fields: schema, version, run_id, mode, inputs_sha256, dataset_sha256,
                  status ("running", "paused" or "stopped"), processed (input IDs), usage (policy.usage()),
                  stop_reason (None or a string)

SEEDED values only. Standard library only; no network.
"""

import json
import pathlib
import tempfile
import unittest

from _support import load

state, IMPORT_ERROR = load("state")

USAGE = {"employers": 1, "tool_calls": {"total": 2, "by_employer": {"001": 2}},
         "model_calls": {"total": 1, "by_employer": {"001": 1}}, "elapsed_seconds": 12.5}


class StateCase(unittest.TestCase):
    def setUp(self):
        if state is None:
            self.fail(f"agent.state is not importable: {IMPORT_ERROR}")
        self._tmp = tempfile.TemporaryDirectory()
        self.run_dir = pathlib.Path(self._tmp.name) / "runs" / "SEEDED-RUN-1"
        self.store = state.RunState(self.run_dir)
        self.first = self.store.initialize("SEEDED-RUN-1", "replay", "a" * 64, "b" * 64)

    def tearDown(self):
        self._tmp.cleanup()

    def state_file(self):
        return self.run_dir / "state" / "run-state.json"


class RunStateTests(StateCase):
    def test_initialize_writes_version_1(self):
        s = self.first["state"]
        self.assertEqual(self.first["version"], 1)
        self.assertEqual(s["schema"], state.SCHEMA)
        self.assertEqual((s["run_id"], s["mode"], s["status"], s["processed"], s["stop_reason"]),
                         ("SEEDED-RUN-1", "replay", "running", [], None))
        self.assertEqual((s["inputs_sha256"], s["dataset_sha256"]), ("a" * 64, "b" * 64))
        self.assertEqual(len(self.store.history()), 1)

    def test_initialize_twice_refused(self):
        before = self.state_file().read_bytes()
        with self.assertRaises(state.StateError):
            self.store.initialize("SEEDED-RUN-1", "replay", "a" * 64, "b" * 64)
        self.assertEqual(self.state_file().read_bytes(), before)

    def test_commit_increments_version_and_appends_history(self):
        result = self.store.commit(1, {"processed": ["001"], "usage": USAGE})
        self.assertEqual(result["version"], 2)
        current = self.store.read()
        self.assertEqual(current["state"]["processed"], ["001"])
        self.assertEqual(current["state"]["usage"], USAGE)
        self.assertEqual([h["version"] for h in self.store.history()], [1, 2])

    def test_stale_write_rejected_and_logged(self):
        self.store.commit(1, {"processed": ["001"]})
        before = self.state_file().read_bytes()
        history_before = self.store.history()
        with self.assertRaises(state.StaleWriteError) as caught:
            self.store.commit(1, {"processed": ["001", "002"]})
        self.assertEqual((caught.exception.record["expected_version"], caught.exception.record["actual_version"]),
                         (1, 2))
        self.assertEqual(self.state_file().read_bytes(), before)
        self.assertEqual(self.store.history(), history_before)
        lines = (self.run_dir / "state" / "rejections.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertTrue(json.loads(lines[0])["timestamp"].endswith("+00:00"))

    def test_only_run_fields_can_be_updated(self):
        before = self.state_file().read_bytes()
        for bad in ({"run_id": "OTHER"}, {"version": 9}, {"inputs_sha256": "c" * 64}, {"labels": []},
                    {"status": "approved"}):
            with self.subTest(updates=bad), self.assertRaises(state.SchemaError):
                self.store.commit(1, bad)
        self.assertEqual(self.state_file().read_bytes(), before)

    def test_reopen_preserves_pause_and_budget(self):
        """PLAN section 3 and 8.8: the state persists when paused; resuming does not reset the budget."""
        self.store.commit(1, {"status": "paused", "processed": ["001"], "usage": USAGE,
                              "stop_reason": "paused"})
        reopened = state.RunState(self.run_dir).read()
        self.assertEqual(reopened["state"]["status"], "paused")
        self.assertEqual(reopened["state"]["usage"], USAGE)
        self.assertEqual(reopened["state"]["processed"], ["001"])
        self.assertEqual(reopened["version"], 2)

    def test_corrupted_or_missing_state_raises(self):
        self.state_file().write_text("{not json", encoding="utf-8")
        with self.assertRaises(state.SchemaError):
            state.RunState(self.run_dir).read()
        self.state_file().write_text(json.dumps({"schema": "js4-memory/1"}), encoding="utf-8")
        with self.assertRaises(state.SchemaError):
            state.RunState(self.run_dir).read()
        with self.assertRaises(state.UninitializedError):
            state.RunState(self.run_dir.parent / "NEVER-STARTED").read()

    def test_files_only_inside_state_subdir(self):
        """ACTION-SURFACE section 2: run state lives in runs/<run_id>/state/."""
        self.store.commit(1, {"processed": ["001"]})
        written = [p for p in self.run_dir.rglob("*") if p.is_file()]
        self.assertTrue(written)
        for path in written:
            self.assertEqual(path.parent, self.run_dir / "state", str(path))
