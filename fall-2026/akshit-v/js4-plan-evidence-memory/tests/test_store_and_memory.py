"""The write protocol (C1), the stale-write refusal, the lost-update wrong version, memory S-1/S0/S8."""
import json
import shutil
import threading
import unittest
import uuid

from agent4 import diff, memory, notes, policy, store
from tests import wrong_versions as wv


class Tmp(unittest.TestCase):
    def setUp(self):
        self.dir = policy.OUT / "test_tmp" / uuid.uuid4().hex[:8]
        self.dir.mkdir(parents=True)
        self.path = self.dir / "notes.json"

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class WriteProtocol(Tmp):
    def test_versions_increase_and_history_is_kept(self):
        a = store.write(self.path, {"x": 1}, based_on=0, who="t")
        b = store.write(self.path, {"x": 2}, based_on=1, who="t")
        self.assertEqual((a["version"], b["version"]), (1, 2))
        self.assertEqual(json.loads((self.dir / "notes.v1.json").read_text())["data"], {"x": 1})
        self.assertFalse((self.dir / "notes.json.lock").exists())

    def test_stale_write_is_refused_and_nothing_changes(self):
        store.write(self.path, {"x": 1}, based_on=0, who="t")
        store.write(self.path, {"x": 2}, based_on=1, who="t")
        before = self.path.read_bytes()
        with self.assertRaises(store.StaleWrite) as cm:
            store.write(self.path, {"x": "stale"}, based_on=1, who="slow")
        self.assertEqual((cm.exception.based_on, cm.exception.on_disk), (1, 2))
        self.assertEqual(self.path.read_bytes(), before)

    def test_held_lock_refuses_after_waiting(self):
        store.write(self.path, {}, based_on=0, who="t")
        (self.dir / "notes.json.lock").write_text(json.dumps({"who": "other", "at": "x"}))
        with self.assertRaises(store.LockBusy):
            store.write(self.path, {"x": 1}, based_on=1, who="t", wait=0.2)
        self.assertEqual(store.read(self.path)["version"], 1)


class LostUpdate(Tmp):
    """The premortem, in miniature: A and B both read version 1, then both write."""

    def setUp(self):
        super().setUp()
        store.write(self.path, {"notes": ["base"]}, based_on=0, who="setup")

    def test_wrong_version_loses_A_notes(self):
        base = store.read(self.path)
        a_data = {"notes": base["doc"]["data"]["notes"] + ["A"]}
        b_data = {"notes": base["doc"]["data"]["notes"] + ["B"]}
        # B passes its check, then A writes before B does: B overwrites A.
        wv.naive_check_then_write(self.path, b_data, 1, "B",
                                  between=lambda: wv.naive_check_then_write(self.path, a_data, 1, "A"))
        self.assertEqual(store.read(self.path)["doc"]["data"]["notes"], ["base", "B"])   # A's note is gone

    def test_protocol_refuses_B_and_B_reapplies(self):
        base = store.read(self.path)                                   # A and B both read version 1
        b_data = {"notes": base["doc"]["data"]["notes"] + ["B"]}
        store.write(self.path, {"notes": base["doc"]["data"]["notes"] + ["A"]}, based_on=1, who="A")   # A -> v2
        with self.assertRaises(store.StaleWrite):                      # B's write, based on v1, is refused
            store.write(self.path, b_data, based_on=1, who="B")
        self.assertEqual(store.read(self.path)["doc"]["data"]["notes"], ["base", "A"])   # A's note survived
        notes.add(["B"], who="B", path=self.path)                      # B re-reads v2 and re-applies -> v3
        self.assertEqual(store.read(self.path)["doc"]["data"]["notes"], ["base", "A", "B"])
        self.assertEqual(store.read(self.path)["version"], 3)

    def test_two_threads_at_once_lose_nothing(self):
        def add(tag):
            for i in range(5):
                store.update(self.path, lambda d, t=f"{tag}{i}": {"notes": d["notes"] + [t]}, who=tag, attempts=50)
        ts = [threading.Thread(target=add, args=(t,)) for t in "AB"]
        [t.start() for t in ts]
        [t.join() for t in ts]
        got = store.read(self.path)["doc"]["data"]["notes"]
        self.assertEqual(sorted(got), sorted(["base"] + [f"{t}{i}" for t in "AB" for i in range(5)]))
        self.assertEqual(store.read(self.path)["version"], 11)


class Memory(Tmp):
    def test_S0_refuses_without_memory(self):
        with self.assertRaises(memory.MemoryMissing):
            memory.read_snapshot(self.dir / "state.json")

    def test_four_sets_partition_and_reappeared(self):
        E = {"b:x:1": {"board": "b:x", "status": "live"}, "b:x:2": {"board": "b:x", "status": "live"},
             "b:x:3": {"board": "b:x", "status": "gone"}}
        today = {"b:x:1", "b:x:3", "b:x:9"}
        s = diff.four_sets("b:x", today, E)
        self.assertEqual(s, {"new": ["b:x:9"], "still_listed": ["b:x:1"], "reappeared": ["b:x:3"], "disappeared": ["b:x:2"]})
        diff.partition_test("b:x", today, E, s)
        with self.assertRaises(diff.EdgeTestFailed):
            diff.partition_test("b:x", today, E, {**s, "reappeared": []})   # the v1 plan's three sets

    def test_next_data_records_provenance_for_gone(self):
        snap = {"entries": {"greenhouse:f:1": {"id": "greenhouse:f:1", "board": "greenhouse:f", "title": "t",
                                               "status": "live", "evidence": "board_list", "source_run": "r0",
                                               "source_url": "u0", "source_sha256": "s0", "observed_at": "o0",
                                               "first_seen_run": "r0"}},
                "boards": {}, "runs_applied": ["r0"]}
        w = {"boards": {"greenhouse:f": {"outcome": "ok", "url": "u1", "sha256": "s1", "postings_today": [],
                                         "sets": {"disappeared": ["greenhouse:f:1"]}}},
             "liveness": {"greenhouse:f:1": {"label": "gone", "url": "pu", "sha256": "ps", "at": "pt"}}}
        e = memory.next_data(snap, [w], "r1", "o1")["entries"]["greenhouse:f:1"]
        self.assertEqual((e["status"], e["evidence"], e["source_url"], e["source_run"]), ("gone", "per_posting_get", "pu", "r1"))
        for k in memory.PROVENANCE:
            self.assertTrue(e[k])


if __name__ == "__main__":
    unittest.main()
