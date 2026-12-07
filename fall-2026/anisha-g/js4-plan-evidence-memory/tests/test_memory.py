"""PLAN.md §5 and v1.1 §10.3-10.6: the versioned store, the revision rule, the merge rule, the diff and the board gate.
Written BEFORE any js4 code (see logs/00)."""
import json, os, tempfile, threading, unittest
from pathlib import Path
from js4.memory import Store, StaleWrite
from js4.merge import merge
from js4.diff import board_gate, compute_diff


class TestStore(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()); self.s = Store(self.d / "seen.json")

    def test_empty_store_is_version_0(self):
        snap = self.s.read(); self.assertEqual(snap.version, 0); self.assertEqual(snap.data, {})

    def test_write_bumps_version_and_keeps_old(self):
        v = self.s.write({"a": 1}, expected_version=0, writer="t"); self.assertEqual(v, 1)
        v = self.s.write({"a": 2}, expected_version=1, writer="t"); self.assertEqual(v, 2)
        self.assertEqual(self.s.read().data, {"a": 2})
        self.assertTrue((self.d / "versions" / "seen.v0001.json").exists())
        self.assertEqual(json.loads((self.d / "versions" / "seen.v0001.json").read_text())["data"], {"a": 1})

    def test_stale_write_rejected_and_nothing_written(self):
        self.s.write({"a": 1}, expected_version=0, writer="A")
        before = (self.d / "seen.json").read_bytes()
        with self.assertRaises(StaleWrite): self.s.write({"b": 1}, expected_version=0, writer="B")
        self.assertEqual((self.d / "seen.json").read_bytes(), before)

    def test_lock_is_a_separate_file_never_renamed(self):   # review point 2
        self.assertNotEqual(Path(self.s.lock_path).resolve(), (self.d / "seen.json").resolve())
        self.s.write({"a": 1}, expected_version=0, writer="t")
        ino = os.stat(self.s.lock_path).st_ino
        self.s.write({"a": 2}, expected_version=1, writer="t")
        self.assertEqual(os.stat(self.s.lock_path).st_ino, ino)

    def test_two_threads_same_version_exactly_one_wins(self):
        self.s.write({"n": []}, expected_version=0, writer="init")
        bar = threading.Barrier(2); results = {}
        def w(name):
            snap = self.s.read(); bar.wait()
            try: results[name] = self.s.write({"n": snap.data["n"] + [name]}, snap.version, name)
            except StaleWrite: results[name] = "stale"
        ts = [threading.Thread(target=w, args=(n,)) for n in "AB"]; [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(sorted(map(str, results.values())), ["2", "stale"])
        self.assertEqual(len(self.s.read().data["n"]), 1)


class TestMerge(unittest.TestCase):
    def obs(self, pid, status, at, kind="board-list", **kw):
        return {"id": pid, "status": status, "at": at, "source": {"kind": kind, "at": at}, **kw}

    def test_new_posting_added_with_source(self):
        out = merge({}, [self.obs("g:a:1", "live", "2026-11-27T10:00", title="Analyst", board="g:a")])
        r = out["g:a:1"]; self.assertEqual(r["status"], "live"); self.assertEqual(r["first_seen"], "2026-11-27T10:00")
        self.assertEqual(r["source"]["kind"], "board-list")

    def test_newer_source_wins_and_direct_get_beats_older_list(self):
        mem = merge({}, [self.obs("g:a:1", "live", "2026-11-25T14:11", kind="seeded-from-js3-collection")])
        mem = merge(mem, [self.obs("g:a:1", "gone", "2026-11-27T10:05", kind="direct-get")])
        mem2 = merge(mem, [self.obs("g:a:1", "live", "2026-11-27T10:01", kind="board-list")])   # older evidence
        self.assertEqual(mem2["g:a:1"]["status"], "gone")
        self.assertEqual(mem["g:a:1"]["first_seen"], "2026-11-25T14:11")

    def test_relisted_goes_gone_to_live(self):
        mem = merge({}, [self.obs("g:a:1", "gone", "2026-11-26T09:00", kind="direct-get")])
        mem = merge(mem, [self.obs("g:a:1", "live", "2026-11-27T09:00", kind="board-list")])
        self.assertEqual(mem["g:a:1"]["status"], "live")

    def test_no_observation_leaves_record_untouched(self):
        mem = merge({}, [self.obs("g:a:1", "live", "2026-11-25T14:11")])
        self.assertEqual(merge(mem, []), mem)


class TestDiffAndGate(unittest.TestCase):
    def test_gate(self):
        self.assertEqual(board_gate("ok", n_today=0, remembered_live=100), "suspect")
        self.assertEqual(board_gate("ok", n_today=40, remembered_live=100), "suspect")      # < 50%
        self.assertEqual(board_gate("ok", n_today=60, remembered_live=100), "ok")
        self.assertEqual(board_gate("ok", n_today=3, remembered_live=0), "ok")
        self.assertEqual(board_gate("failed", n_today=None, remembered_live=100), "failed")

    def test_diff_partitions_ok_boards_and_skips_failed(self):
        remembered = {"g:a:1": {"status": "live"}, "g:a:2": {"status": "live"}, "g:b:9": {"status": "live"}}
        today = {"g:a:1": {}, "g:a:3": {}}
        d = compute_diff(remembered, today, {"g:a": "ok", "g:b": "failed"})
        self.assertEqual(d["new"], ["g:a:3"]); self.assertEqual(d["still_listed"], ["g:a:1"])
        self.assertEqual(d["missing_from_list"], ["g:a:2"]); self.assertEqual(d["not_compared"], ["g:b:9"])


if __name__ == "__main__": unittest.main()
