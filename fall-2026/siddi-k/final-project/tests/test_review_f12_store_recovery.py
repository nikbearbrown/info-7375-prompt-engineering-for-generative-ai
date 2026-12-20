"""Review finding 12, judged genuine by Siddi (D21); decided in D22: "Allow recovery only when the existing snapshot is
identical to the intended snapshot. Otherwise, stop safely and document the recovery procedure."

Before this, a crash between saving versions/vN+1.json and installing it left the store stuck: every later write hit
FileExistsError, and deleting the snapshot would break the history rule. "Identical" is read as the same content
apart from the writer's own stamp (written_at, written_by), since every write stamps its own time; recovery installs
the EXISTING snapshot's bytes, so history is never rewritten. Synthetic data only. Written before the fix.
Run: python -m unittest discover -s tests -v"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
from js4 import policy, store  # noqa: E402


class _Crash(Exception):
    pass


class AnInterruptedWriteIsRecoveredOnlyWhenIdentical(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        for name, value in (("ROOT", self.root), ("REFUSALS", self.root / "evidence" / "refusals.jsonl")):
            p = mock.patch.object(policy, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.s = store.Store("state/memory.json")
        self.s.write({"postings": {"a": 1}}, expected_version=0, writer="setup")      # v1, installed
        self.v1 = self.s.path.read_bytes()
        with mock.patch.object(policy, "replace_file", side_effect=_Crash("power cut")):
            with self.assertRaises(_Crash):
                self.s.write({"postings": {"a": 1, "b": 2}}, expected_version=1, writer="run-1")
        self.frozen = self.s.versions / "v2.json"
        self.v2 = self.frozen.read_bytes()

    def test_the_crash_left_the_stuck_state(self):
        self.assertTrue(self.frozen.exists())
        self.assertEqual(self.s.path.read_bytes(), self.v1)

    def test_the_same_write_again_completes_it_with_the_existing_snapshot(self):
        v = self.s.write({"postings": {"a": 1, "b": 2}}, expected_version=1, writer="run-1-again")
        self.assertEqual(v, 2)
        self.assertEqual(self.s.path.read_bytes(), self.v2, "the working file is not the existing snapshot")
        self.assertEqual(self.frozen.read_bytes(), self.v2, "the snapshot was rewritten")

    def test_a_recovery_is_logged(self):
        self.s.write({"postings": {"a": 1, "b": 2}}, expected_version=1, writer="run-1-again")
        log = self.s.path.parent / "memory.recoveries.jsonl"
        self.assertTrue(log.exists())
        rec = json.loads(log.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(rec["version"], 2)

    def test_a_different_write_stops_safely_with_a_reason(self):
        with self.assertRaises(store.InterruptedWrite) as ctx:
            self.s.write({"postings": {"c": 3}}, expected_version=1, writer="run-2")
        self.assertIn("v2.json", str(ctx.exception))
        self.assertEqual(self.s.path.read_bytes(), self.v1, "the working file changed")
        self.assertEqual(self.frozen.read_bytes(), self.v2, "the snapshot changed")
        rej = self.s.rejections.read_text(encoding="utf-8")
        self.assertIn("interrupted", rej)

    def test_an_ordinary_write_is_unchanged(self):
        other = store.Store("notes/notes.json")
        self.assertEqual(other.write({"n": 1}, expected_version=0, writer="w"), 1)
        self.assertEqual(other.write({"n": 2}, expected_version=1, writer="w"), 2)


if __name__ == "__main__":
    unittest.main()
