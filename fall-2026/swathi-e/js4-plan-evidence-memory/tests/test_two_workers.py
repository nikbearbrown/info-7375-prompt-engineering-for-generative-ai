# Added by Claude Code (Opus 5.5) on 2026-11-28, after PREMORTEM.md was committed (92e94a96)
"""Two workers sharing memory and one notes file: PLAN.md sections 6, 7, 12; PREMORTEM.md sections 5-6."""

import collections
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

from _support import JS4_ROOT, block_network, unblock_network
from agent import memory, notes

setUpModule = block_network
tearDownModule = unblock_network

NOTES_PER_WORKER = 50


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def board(ids):
    return {"status": "complete", "ids": ids, "source_ref": "seeded:two-workers", "observed_on": "2026-11-28"}


class TempDirTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()


class MemoryLostUpdateTests(TempDirTestCase):
    """PREMORTEM.md section 5: A reads, B reads the same version, A commits, B commits with the old version."""

    def setUp(self):
        super().setUp()
        (self.dir / "state").mkdir()
        self.store = memory.VersionedStore(self.dir / "state")
        self.store.initialize("seed-0")

    def test_second_writer_with_old_version_is_rejected_and_first_change_kept(self):
        a_view = self.store.read()
        b_view = self.store.read()
        self.assertEqual(a_view["version"], b_view["version"])
        a_proposal = memory.prepare_proposal(a_view, {"board-a": board(["101"])}, [], "run-a")
        b_proposal = memory.prepare_proposal(b_view, {"board-b": board(["202"])}, [], "run-b")

        a_result = self.store.commit(a_proposal, "worker-A", "run-a")
        self.assertEqual(a_result["version"], a_view["version"] + 1)
        sha_after_a = sha(self.store.state_path)
        history_after_a = self.store.history_path.read_bytes()

        with self.assertRaises(memory.StaleWriteError) as ctx:
            self.store.commit(b_proposal, "worker-B", "run-b")
        self.assertEqual(ctx.exception.record["expected_version"], b_view["version"])
        self.assertEqual(ctx.exception.record["actual_version"], a_result["version"])
        self.assertEqual(sha(self.store.state_path), sha_after_a)
        self.assertEqual(self.store.history_path.read_bytes(), history_after_a)
        lines = self.store.rejections_path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["worker"], "worker-B")

        postings = self.store.read()["state"]["postings"]
        self.assertIn("101", postings.get("board-a", {}))
        self.assertNotIn("board-b", postings)


class Js3StyleLastWriterWinsSimulation(TempDirTestCase):
    """Contrast only: a simulation of the JS3 approach (whole state file rewritten, no version check).

    It deliberately does not use agent/memory.py, so it has none of its protection."""

    def test_simulated_js3_last_writer_wins_loses_the_first_update(self):
        state_file = self.dir / "seen_ids.json"
        state_file.write_text(json.dumps({"board-a": [], "board-b": []}), encoding="utf-8")
        a_view = json.loads(state_file.read_text(encoding="utf-8"))
        b_view = json.loads(state_file.read_text(encoding="utf-8"))
        a_view["board-a"].append("101")
        state_file.write_text(json.dumps(a_view), encoding="utf-8")  # A writes the whole file
        b_view["board-b"].append("202")
        state_file.write_text(json.dumps(b_view), encoding="utf-8")  # B overwrites it from its old view
        final = json.loads(state_file.read_text(encoding="utf-8"))
        self.assertEqual(final["board-b"], ["202"])
        self.assertEqual(final["board-a"], [], "the simulated JS3 write keeps A's update; expected it to be lost")


def note(worker, i=0):
    return {"worker": worker, "run": "run-two-workers", "board": "example-board-a", "posting_id": str(5000000 + i),
            "source": "seeded:two-workers", "status": "passed", "timestamp": "2026-11-28T12:00:00+00:00"}


class NotesDeterministicTests(TempDirTestCase):
    def test_a_then_b_append_and_earlier_lines_are_unchanged(self):
        path = self.dir / "notes.jsonl"
        notes.append_note(path, note("earlier-worker", 1))
        notes.append_note(path, note("earlier-worker", 2))
        before = path.read_bytes()
        notes.append_note(path, note("worker-A", 3))
        notes.append_note(path, note("worker-B", 4))
        after = path.read_bytes()
        self.assertEqual(after[:len(before)], before)
        new_lines = after[len(before):].decode("utf-8").splitlines()
        self.assertEqual([json.loads(line)["worker"] for line in new_lines], ["worker-A", "worker-B"])


CHILD = r"""
import pathlib, sys, time
sys.path.insert(0, sys.argv[1])
from agent import notes
path, worker, go = pathlib.Path(sys.argv[2]), sys.argv[3], pathlib.Path(sys.argv[4])
deadline = time.monotonic() + 20
while not go.exists():
    if time.monotonic() > deadline:
        sys.exit("start signal never came")
    time.sleep(0.001)
for i in range(int(sys.argv[5])):
    notes.append_note(path, {"worker": worker, "run": "run-concurrent", "board": "example-board-a",
                             "posting_id": str(6000000 + i), "source": "seeded:two-workers",
                             "status": "passed", "timestamp": "2026-11-28T12:00:00+00:00"})
"""


class NotesConcurrentProcessTests(TempDirTestCase):
    """Two real processes append to one notes file at the same time through agent/notes.py's lock."""

    def test_two_processes_append_fifty_notes_each_without_broken_lines(self):
        path = self.dir / "notes.jsonl"
        notes.append_note(path, note("earlier-worker"))
        before = path.read_bytes()
        go = self.dir / "go"
        workers = []
        for worker in ("worker-A", "worker-B"):
            workers.append(subprocess.Popen(
                [sys.executable, "-I", "-B", "-c", CHILD, str(JS4_ROOT), str(path), worker, str(go),
                 str(NOTES_PER_WORKER)], stderr=subprocess.PIPE))
        time.sleep(0.2)  # both processes are waiting at the start signal
        go.touch()
        for proc in workers:
            _, err = proc.communicate(timeout=60)
            self.assertEqual(proc.returncode, 0, err.decode("utf-8", "replace"))

        after = path.read_bytes()
        self.assertEqual(after[:len(before)], before)
        self.assertTrue(after.endswith(b"\n"))
        new_lines = after[len(before):].decode("utf-8").split("\n")[:-1]
        self.assertEqual(len(new_lines), 2 * NOTES_PER_WORKER)
        records = [json.loads(line) for line in new_lines]  # a broken or merged line fails here
        for record in records:
            self.assertEqual(set(record), set(notes.REQUIRED_FIELDS))
        self.assertEqual(collections.Counter(r["worker"] for r in records),
                         {"worker-A": NOTES_PER_WORKER, "worker-B": NOTES_PER_WORKER})
        for worker in ("worker-A", "worker-B"):
            ids = [r["posting_id"] for r in records if r["worker"] == worker]
            self.assertEqual(ids, [str(6000000 + i) for i in range(NOTES_PER_WORKER)], worker)


if __name__ == "__main__":
    unittest.main()
