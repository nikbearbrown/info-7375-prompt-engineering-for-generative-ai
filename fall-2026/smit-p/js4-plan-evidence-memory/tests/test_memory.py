"""Tests for the revision rule (PLAN section 4, rule M1), written before the first run.

    python3 -m unittest discover -s tests -v
"""
import json
import multiprocessing as mp
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import memory  # noqa: E402


def _race(path, name, barrier, q):
    snap = memory.read(path)
    barrier.wait()                       # both workers hold the same version before either writes
    try:
        v = memory.write(path, snap["version"], {**(snap["data"] or {}), name: True}, name, "test")
        q.put((name, "ACCEPTED", v))
    except memory.StaleWrite as e:
        q.put((name, "REJECTED", e.found))


class RevisionRule(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "state.json")

    def tearDown(self):
        self.tmp.cleanup()

    def log(self):
        with open(self.path + ".log.jsonl") as f:
            return [json.loads(x) for x in f]

    def test_versions_count_up_and_are_kept(self):
        self.assertEqual(memory.write(self.path, 0, {"a": 1}, "W", "r"), 1)
        self.assertEqual(memory.write(self.path, 1, {"a": 2}, "W", "r"), 2)
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "state.v1.json")))
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "state.v2.json")))
        self.assertEqual(memory.read(self.path)["data"], {"a": 2})

    def test_stale_write_is_rejected_logged_and_changes_nothing(self):
        memory.write(self.path, 0, {"a": 1}, "W", "r")
        memory.write(self.path, 1, {"a": 2}, "W", "r")
        with self.assertRaises(memory.StaleWrite):
            memory.write(self.path, 1, {"a": "stale"}, "X", "r")
        self.assertEqual(memory.read(self.path)["data"], {"a": 2})
        self.assertEqual(self.log()[-1]["result"], "REJECTED")
        self.assertEqual((self.log()[-1]["read_version"], self.log()[-1]["file_version"]), (1, 2))

    def test_update_reapplies_to_the_new_version(self):
        memory.write(self.path, 0, {"x": 1}, "W", "r")
        calls = []

        def change(data):
            calls.append(dict(data))
            if len(calls) == 1:          # someone else writes between our read and our write
                memory.write(self.path, 1, {**data, "other": True}, "OTHER", "r")
            return {**data, "mine": True}
        v = memory.update(self.path, change, "ME", "r")
        self.assertEqual(v, 3)
        self.assertEqual(memory.read(self.path)["data"], {"x": 1, "other": True, "mine": True})
        self.assertEqual(calls[1], {"x": 1, "other": True})       # re-applied to the new data, not the old

    def test_second_rejection_stops(self):
        memory.write(self.path, 0, {}, "W", "r")

        def always_raced(data):
            snap = memory.read(self.path)
            memory.write(self.path, snap["version"], {"n": snap["version"]}, "OTHER", "r")
            return {"mine": True}
        with self.assertRaises(memory.StaleWrite):
            memory.update(self.path, always_raced, "ME", "r", retries=1)
        self.assertNotIn("mine", memory.read(self.path)["data"])

    def test_two_processes_same_version_one_wins(self):
        memory.write(self.path, 0, {}, "INIT", "r")
        barrier, q = mp.Barrier(2), mp.Queue()
        ps = [mp.Process(target=_race, args=(self.path, n, barrier, q)) for n in ("GH", "LA")]
        for p in ps:
            p.start()
        for p in ps:
            p.join()
        results = sorted(q.get() for _ in ps)
        self.assertEqual(sorted(r[1] for r in results), ["ACCEPTED", "REJECTED"])
        self.assertEqual(memory.read(self.path)["version"], 2)


if __name__ == "__main__":
    unittest.main()
