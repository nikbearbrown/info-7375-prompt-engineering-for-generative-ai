"""js4.notes: batched versioned writes, stale handling, forced interleaving."""

import tempfile
import unittest
from pathlib import Path

from js4.notes import (NOTES_PATH, NotesError, NotesStopped, entries_for_run,
                       make_entry, write_batch)
from js4.store import Store
from js4.trace import Trace

RUN = "R1"


def batch(worker, ids, run=RUN, **extra):
    return [make_entry(run, worker, i, **extra) for i in ids]


class NotesCase(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "out" / "state").mkdir(parents=True)
        self.store = Store(NOTES_PATH, root=self.root)
        self.trace = Trace()

    def tearDown(self):
        self._tmp.cleanup()

    def entries(self):
        return self.store.read()[0]["entries"]

    def owners(self):
        return sorted((e["worker"], e["posting_id"]) for e in self.entries())


class BasicTests(NotesCase):

    def test_one_write_per_worker(self):
        write_batch(self.store, RUN, "A", batch("A", [1, 2, 3]), self.trace)
        write_batch(self.store, RUN, "B", batch("B", [1]), self.trace)
        self.assertEqual(len(self.trace.of("notes_write")), 2)
        self.assertEqual(self.store.read()[1], 2)
        self.assertEqual(self.owners(), [("A", 1), ("A", 2), ("A", 3),
                                         ("B", 1)])

    def test_entries_must_match_run_and_worker(self):
        with self.assertRaises(NotesError):
            write_batch(self.store, RUN, "A", batch("B", [1]), self.trace)
        with self.assertRaises(NotesError):
            write_batch(self.store, RUN, "A", batch("A", [1], run="R0"),
                        self.trace)
        with self.assertRaises(NotesError):
            write_batch(self.store, RUN, "A", [{"run_id": RUN, "worker": "A"}],
                        self.trace)
        self.assertEqual(self.store.read()[1], 0)

    def test_empty_batch_and_duplicate_ids_refused(self):
        with self.assertRaises(NotesError):
            write_batch(self.store, RUN, "A", [], self.trace)
        with self.assertRaises(NotesError):
            write_batch(self.store, RUN, "A", batch("A", [1, 1]), self.trace)

    def test_same_run_worker_cannot_write_twice(self):
        write_batch(self.store, RUN, "A", batch("A", [1]), self.trace)
        with self.assertRaises(NotesError):
            write_batch(self.store, RUN, "A", batch("A", [1]), self.trace)

    def test_entries_for_run_excludes_older_runs(self):
        write_batch(self.store, "R0", "A", batch("A", [9], run="R0"),
                    self.trace)
        write_batch(self.store, RUN, "A", batch("A", [1]), self.trace)
        mine = entries_for_run(self.store.read()[0], RUN)
        self.assertEqual([e["posting_id"] for e in mine], [1])
        self.assertEqual(entries_for_run(None, RUN), [])


class InterleavingTests(NotesCase):
    """PREMORTEM.md: A and B both read N; A writes; B writes from N."""

    def a_writes_during_b(self):
        def hook(worker, attempt):
            if worker == "B" and attempt == 1:
                write_batch(self.store, RUN, "A", batch("A", [1, 2]),
                            self.trace)
        return hook

    def test_stale_b_is_rejected_then_reapplied(self):
        b_entries = batch("B", [1], verdict="fit", quoted_evidence=["x"])
        result = write_batch(self.store, RUN, "B", b_entries, self.trace,
                             hook=self.a_writes_during_b())
        stale = self.trace.of("notes_stale")
        self.assertEqual(len(stale), 1)
        self.assertEqual((stale[0]["expected_version"],
                          stale[0]["found_version"]), (0, 1))
        self.assertIsNone(stale[0]["expected_sha256"])
        self.assertIsNotNone(stale[0]["found_sha256"])
        self.assertEqual(result["attempts"], 2)
        self.assertEqual(self.store.read()[1], 2)                 # N+2
        self.assertEqual(self.owners(), [("A", 1), ("A", 2), ("B", 1)])

    def test_reapply_uses_same_entries_without_recompute(self):
        b_entries = batch("B", [1], verdict="fit")
        write_batch(self.store, RUN, "B", b_entries, self.trace,
                    hook=self.a_writes_during_b())
        reapply = self.trace.of("notes_reapply")[0]
        self.assertEqual((reapply["recomputed"], reapply["claude_calls"]),
                         (False, 0))
        b_in_file = [e for e in self.entries() if e["worker"] == "B"]
        self.assertEqual(b_in_file, b_entries)

    def test_stale_twice_stops(self):
        counter = iter(range(100, 200))

        def hook(worker, attempt):
            if worker == "B":
                write_batch(self.store, RUN, "A", batch("A", [next(counter)]),
                            self.trace)
        with self.assertRaises(NotesStopped):
            write_batch(self.store, RUN, "B", batch("B", [1]), self.trace,
                        hook=hook)
        self.assertEqual(len(self.trace.of("notes_stale")), 2)
        self.assertEqual(len(self.trace.of("notes_stopped")), 1)
        self.assertNotIn("B", {w for w, _ in self.owners()})

    def test_without_version_check_a_is_lost(self):
        """Demo-only flag: the naive write erases A's entries silently."""
        write_batch(self.store, RUN, "B", batch("B", [1]), self.trace,
                    hook=self.a_writes_during_b(), version_check=False)
        self.assertEqual(self.owners(), [("B", 1)])
        self.assertEqual(self.trace.of("notes_stale"), [])
        self.assertEqual(len(self.trace.of("notes_write_UNCHECKED")), 1)

    def test_previous_versions_are_archived(self):
        write_batch(self.store, RUN, "B", batch("B", [1]), self.trace,
                    hook=self.a_writes_during_b())
        self.assertEqual([v for v, _ in self.store.history()], [1])
        archived = self.store.read_archived(1)[0]["entries"]
        self.assertEqual({e["worker"] for e in archived}, {"A"})


if __name__ == "__main__":
    unittest.main()
