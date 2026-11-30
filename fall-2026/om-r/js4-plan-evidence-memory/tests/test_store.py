"""PLAN.md section 7: versioned store with stale-write rejection, where the
compare and the replace happen under one exclusive flock (revision R2)."""
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

from js4 import store
from js4.permissions import WritePolicy


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for d in ("evidence", "state", "logs"):
            (self.root / d).mkdir()
        self.s = store.VersionedStore(self.root / "state" / "memory.json", WritePolicy(self.root))

    def tearDown(self):
        self.tmp.cleanup()


class Versions(Base):
    def test_absent_is_version_0(self):
        self.assertEqual(self.s.read(), (0, None))

    def test_every_successful_write_increments(self):
        v = self.s.write({"x": 1}, expected_version=0, writer="t")
        self.assertEqual(v, 1)
        v = self.s.write({"x": 2}, expected_version=1, writer="t")
        self.assertEqual(v, 2)
        ver, data = self.s.read()
        self.assertEqual((ver, data["x"], data["version"]), (2, 2, 2))
        self.assertEqual(data["written_by"], "t")

    def test_every_version_is_snapshotted(self):
        self.s.write({"x": 1}, expected_version=0, writer="t")
        self.s.write({"x": 2}, expected_version=1, writer="t")
        h = self.root / "logs" / "memory_history"
        self.assertEqual(sorted(p.name for p in h.iterdir()), ["v1.json", "v2.json"])
        self.assertEqual(json.loads((h / "v1.json").read_text())["x"], 1)

    def test_caller_cannot_set_version(self):
        self.s.write({"version": 99}, expected_version=0, writer="t")
        self.assertEqual(self.s.read()[0], 1)


class StaleWriteRace(Base):
    def test_constructed_race_second_writer_rejected_file_unchanged(self):
        """A and B both read version 1. B writes first (-> 2). A then writes
        with expected_version=1: REJECTED, and the file still holds B's write."""
        self.s.write({"who": "seed"}, expected_version=0, writer="seed")
        va, _ = self.s.read()      # worker A reads v1
        vb, _ = self.s.read()      # worker B reads v1
        self.assertEqual((va, vb), (1, 1))
        self.assertEqual(self.s.write({"who": "B"}, expected_version=vb, writer="B"), 2)
        before = (self.root / "state" / "memory.json").read_bytes()
        with self.assertRaises(store.StaleWrite) as cm:
            self.s.write({"who": "A"}, expected_version=va, writer="A")
        self.assertEqual((cm.exception.expected, cm.exception.actual), (1, 2))
        self.assertEqual((self.root / "state" / "memory.json").read_bytes(), before)
        self.assertEqual(self.s.read()[1]["who"], "B")

    def test_rejections_are_recorded(self):
        self.s.write({}, expected_version=0, writer="seed")
        with self.assertRaises(store.StaleWrite):
            self.s.write({}, expected_version=0, writer="late")
        log = [json.loads(l) for l in (self.root / "logs" / "store_events.jsonl").read_text().splitlines()]
        self.assertEqual([e["event"] for e in log], ["write", "stale_write_rejected"])
        self.assertEqual(log[1]["writer"], "late")

    def test_lock_makes_compare_and_replace_atomic(self):
        """Writer 1 is paused INSIDE its critical section (after the compare,
        before the replace). Writer 2, same expected version, must wait for
        the lock and then be rejected - not slip in between."""
        self.s.write({}, expected_version=0, writer="seed")
        inside, release = threading.Event(), threading.Event()

        def pause():
            inside.set()
            release.wait(5)

        slow = store.VersionedStore(self.s.path, self.s.policy, _between_compare_and_replace=pause)
        results = {}

        def w1():
            results["w1"] = slow.write({"who": "w1"}, expected_version=1, writer="w1")

        def w2():
            try:
                results["w2"] = self.s.write({"who": "w2"}, expected_version=1, writer="w2")
            except store.StaleWrite as e:
                results["w2"] = e

        t1 = threading.Thread(target=w1)
        t2 = threading.Thread(target=w2)
        t1.start()
        try:
            self.assertTrue(inside.wait(5))
            t2.start()
            time.sleep(0.3)
            w2_blocked = t2.is_alive()
        finally:
            release.set()
            t1.join(5)
            if t2.is_alive() or t2.ident:
                t2.join(5)
        self.assertTrue(w2_blocked, "w2 should have been blocked on the lock")
        self.assertEqual(results["w1"], 2)
        self.assertIsInstance(results["w2"], store.StaleWrite)
        self.assertEqual(self.s.read()[1]["who"], "w1")

    def test_corrupt_file_is_an_error_not_version_0(self):
        (self.root / "state" / "memory.json").write_text("{not json")
        with self.assertRaises(store.StoreCorrupt):
            self.s.read()
        with self.assertRaises(store.StoreCorrupt):
            self.s.write({}, expected_version=0, writer="t")
