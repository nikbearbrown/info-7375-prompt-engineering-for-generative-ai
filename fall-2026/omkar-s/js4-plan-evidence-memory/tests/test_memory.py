"""The shared memory: versions, the stale-write rejection, the lock, the rebase rule, the human path."""
import json
import multiprocessing as mp
import os
import shutil
import tempfile
import time
import unittest

from js4 import memory


def _lines(path):
    with open(path, encoding="utf-8") as f:
        return f.readlines()


def rec(v):
    return {"kind": "posting", "facts": {"x": {"value": v, "src": "obs:t"}}}


def _race(state_dir, writer, key, barrier_dir, out_q):
    m = memory.Memory(state_dir)
    base, _ = m.read()
    open(os.path.join(barrier_dir, writer), "w").close()
    while len(os.listdir(barrier_dir)) < 2:  # both have read the same version before either writes
        time.sleep(0.01)
    try:
        r = m.commit(writer, base, {key: rec(writer)}, "race")
        out_q.put((writer, "accepted", r["version"]))
    except memory.StaleWrite as e:
        out_q.put((writer, "rejected", e.proposal_id))


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="js4mem-")
        self.m = memory.Memory(self.d, lock_timeout=0.5)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_absent_file_is_version_0(self):
        v, doc = self.m.read()
        self.assertEqual(v, 0)
        self.assertEqual(doc["records"], {})

    def test_accepted_write_increments_and_saves_every_version(self):
        self.assertEqual(self.m.commit("a", 0, {"k1": rec(1)}, "t")["version"], 1)
        self.assertEqual(self.m.commit("a", 1, {"k2": rec(2)}, "t")["version"], 2)
        self.assertEqual(self.m.read_version(1)["records"].keys(), {"k1"})
        self.assertEqual(self.m.read_version(2)["records"].keys(), {"k1", "k2"})
        v, doc = self.m.read()
        self.assertEqual((v, doc["parent_version"], doc["records"]["k2"]["rev"]), (2, 1, 1))

    def test_stale_write_is_rejected_kept_as_proposal_and_logged(self):
        self.m.commit("a", 0, {"k1": rec(1)}, "t")
        with self.assertRaises(memory.StaleWrite) as cm:
            self.m.commit("b", 0, {"k2": rec(2)}, "t")
        v, doc = self.m.read()
        self.assertEqual(v, 1)
        self.assertNotIn("k2", doc["records"])  # nothing of the stale write landed
        prop = self.m.load_proposal(cm.exception.proposal_id)
        self.assertEqual((prop["status"], prop["base_version"], prop["rejected_at_version"]), ("pending", 0, 1))
        rows = [json.loads(l) for l in _lines(os.path.join(self.d, "writes.jsonl"))]
        self.assertEqual([r["result"] for r in rows], ["accepted", "rejected_stale"])

    def test_saved_version_is_never_overwritten(self):
        self.m.commit("a", 0, {"k1": rec(1)}, "t")
        with self.assertRaises(FileExistsError):
            self.m._write_version(1, {"version": 1, "records": {}})

    def test_lock_held_means_no_write(self):
        open(os.path.join(self.d, ".lock"), "w").close()  # another writer holds the lock (or crashed holding it)
        with self.assertRaises(memory.LockTimeout):
            self.m.commit("a", 0, {"k1": rec(1)}, "t")
        self.assertEqual(self.m.read()[0], 0)
        self.assertFalse(os.path.exists(os.path.join(self.d, "writes.jsonl")))

    def test_compare_happens_inside_the_lock(self):
        """While a commit holds the lock, a second process's commit cannot complete."""
        seen = {}

        def inside():
            seen["lock_exists"] = os.path.exists(os.path.join(self.d, ".lock"))
        self.m.commit("a", 0, {"k1": rec(1)}, "t", _hook_inside_lock=inside)
        self.assertTrue(seen["lock_exists"])
        self.assertFalse(os.path.exists(os.path.join(self.d, ".lock")))

    def test_two_processes_same_base_exactly_one_accepted(self):
        bar = tempfile.mkdtemp()
        q = mp.get_context("spawn").Queue()
        ps = [mp.get_context("spawn").Process(target=_race, args=(self.d, w, f"k-{w}", bar, q)) for w in ("G", "AL")]
        [p.start() for p in ps]
        [p.join(20) for p in ps]
        res = sorted(q.get(timeout=5) for _ in ps)
        self.assertEqual(sorted(r[1] for r in res), ["accepted", "rejected"])
        acc = [json.loads(l) for l in _lines(os.path.join(self.d, "writes.jsonl")) if '"accepted"' in l]
        self.assertEqual([r["new_version"] for r in acc], [1])
        shutil.rmtree(bar)

    def test_reconcile_rebases_only_when_keys_are_disjoint(self):
        self.m.commit("G", 0, {"g1": rec(1)}, "t")
        with self.assertRaises(memory.StaleWrite) as cm:
            self.m.commit("AL", 0, {"a1": rec(2)}, "t")
        out = self.m.reconcile(cm.exception.proposal_id)
        self.assertEqual(out["result"], "rebased")
        v, doc = self.m.read()
        self.assertEqual((v, sorted(doc["records"])), (2, ["a1", "g1"]))
        self.assertEqual(self.m.load_proposal(cm.exception.proposal_id)["status"], "rebased")

    def test_overlap_needs_review_and_changes_nothing(self):
        self.m.commit("G", 0, {"shared": rec("G")}, "t")
        with self.assertRaises(memory.StaleWrite) as cm:
            self.m.commit("AL", 0, {"shared": rec("AL")}, "t")
        out = self.m.reconcile(cm.exception.proposal_id)
        self.assertEqual(out["result"], "needs_review")
        self.assertEqual(out["overlap"], ["shared"])
        v, doc = self.m.read()
        self.assertEqual((v, doc["records"]["shared"]["facts"]["x"]["value"]), (1, "G"))

    def test_resolve_needs_a_reason_and_reject_keeps_the_record(self):
        self.m.commit("G", 0, {"shared": rec("G")}, "t")
        with self.assertRaises(memory.StaleWrite) as cm:
            self.m.commit("AL", 0, {"shared": rec("AL")}, "t")
        pid = cm.exception.proposal_id
        self.m.reconcile(pid)
        with self.assertRaises(ValueError):
            self.m.resolve(pid, "reject", "Omkar", "  ")
        self.assertEqual(self.m.resolve(pid, "reject", "Omkar", "G read the board itself")["result"], "rejected")
        self.assertEqual(self.m.read()[1]["records"]["shared"]["facts"]["x"]["value"], "G")
        self.assertEqual(self.m.read()[0], 1)

    def test_resolve_accept_is_a_logged_human_write(self):
        self.m.commit("G", 0, {"shared": rec("G")}, "t")
        with self.assertRaises(memory.StaleWrite) as cm:
            self.m.commit("AL", 0, {"shared": rec("AL")}, "t")
        pid = cm.exception.proposal_id
        self.m.reconcile(pid)
        self.assertEqual(self.m.resolve(pid, "accept", "Omkar", "AL saw it later")["version"], 2)
        rows = [json.loads(l) for l in _lines(os.path.join(self.d, "writes.jsonl"))]
        self.assertEqual(rows[-1]["writer"], "human:Omkar")

    def test_reading_returns_a_copy(self):
        self.m.commit("a", 0, {"k1": rec(1)}, "t")
        _, doc = self.m.read()
        doc["records"]["k1"]["facts"]["x"]["value"] = "changed"
        self.assertEqual(self.m.read()[1]["records"]["k1"]["facts"]["x"]["value"], 1)


class ExpiryTests(unittest.TestCase):
    def test_old_listed_fact_is_shown_as_last_seen(self):
        doc = {"records": {"obs:a": {"observed_utc": "2026-11-17T06:16:31Z"}}}
        fact = {"value": "listed", "src": "obs:a"}
        text, expired = memory.shown_status(doc, fact, "2026-11-28T17:01:15Z", 72)
        self.assertTrue(expired)
        self.assertTrue(text.startswith("last seen listed 2026-11-17T06:16:31Z"))
        self.assertEqual(memory.shown_status(doc, fact, "2026-11-18T06:16:31Z", 72), ("listed", False))
        self.assertEqual(memory.shown_status(doc, {"value": "gone", "src": "obs:a"}, "2026-12-30T00:00:00Z")[0], "gone")


if __name__ == "__main__":
    unittest.main()
