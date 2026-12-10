"""JS4: the memory store and its revision rule (PLAN.md section 6). Written before jsagent/memory.py."""
import gzip
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from jsagent import memory

ROOT = Path(__file__).resolve().parent.parent


def writes(d):
    return [json.loads(l) for l in (Path(d) / "writes.jsonl").read_text().splitlines()]


def add_board(name):
    def change(doc):
        doc["boards"][name] = {"worker": "test"}
    return change


class TestRevisionRule(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name) / "memory"
        self.s = memory.Store(self.d, lock_wait_s=0.3)

    def tearDown(self):
        self.tmp.cleanup()

    def test_empty_store_is_version_0(self):
        v, doc = self.s.read()
        self.assertEqual(v, 0)
        self.assertEqual(doc["postings"], {})
        self.assertEqual(doc["boards"], {})

    def test_accepted_write_bumps_version_saves_copy_and_logs(self):
        v, doc = self.s.read()
        doc["boards"]["samsara"] = {}
        self.assertEqual(self.s.write(v, "W-G", doc, note="t"), 1)
        self.assertEqual(self.s.read()[0], 1)
        saved = json.loads(gzip.decompress((self.d / "versions" / "v0001.json.gz").read_bytes()))
        self.assertEqual(saved["version"], 1)
        self.assertIn("samsara", saved["doc"]["boards"])
        self.assertEqual(writes(self.d)[-1]["outcome"], "accepted")
        self.assertEqual([p.name for p in self.d.iterdir() if p.name.startswith(".tmp")], [])

    def test_stale_write_is_rejected_and_shown(self):
        v, a = self.s.read()
        _, b = self.s.read()
        a["boards"]["samsara"] = {}
        b["boards"]["zoox"] = {}
        self.s.write(v, "W-G", a)
        with self.assertRaises(memory.StaleWrite) as cm:
            self.s.write(v, "W-L", b)
        self.assertEqual((cm.exception.base, cm.exception.current), (0, 1))
        self.assertEqual(set(self.s.read()[1]["boards"]), {"samsara"})          # the newer version is untouched
        last = writes(self.d)[-1]
        self.assertEqual((last["outcome"], last["worker"], last["base"], last["current"]), ("rejected_stale", "W-L", 0, 1))

    def test_update_rereads_and_recomputes_instead_of_resending(self):
        self.s.write(*self.s.read()[:1], "W-G", self.s.read()[1])               # version 1
        competing = {"done": False}

        def before_write():
            if not competing["done"]:
                competing["done"] = True
                memory.update(self.s, "W-G", add_board("samsara"))              # lands between W-L's read and write
        memory.update(self.s, "W-L", add_board("zoox"), before_write=before_write)
        self.assertEqual(set(self.s.read()[1]["boards"]), {"samsara", "zoox"})
        outcomes = [(w["worker"], w["outcome"]) for w in writes(self.d)]
        self.assertIn(("W-L", "rejected_stale"), outcomes)
        rejected = next(w for w in writes(self.d) if w["outcome"] == "rejected_stale")
        accepted = [w for w in writes(self.d) if w["worker"] == "W-L" and w["outcome"] == "accepted"][-1]
        self.assertNotEqual(rejected["base"], accepted["base"])                 # a different write, not a resend

    def test_contention_stops_after_two_rereads(self):
        def always_compete():
            v, doc = self.s.read()
            doc["boards"][f"x{v}"] = {}
            self.s.write(v, "W-G", doc)
        with self.assertRaises(memory.Contention):
            memory.update(self.s, "W-L", add_board("zoox"), rereads=2, before_write=always_compete)
        self.assertEqual(sum(1 for w in writes(self.d) if w["worker"] == "W-L"), 3)


class TestRuleOffLosesUpdates(unittest.TestCase):
    def test_rule_off_silently_loses_an_update(self):
        with tempfile.TemporaryDirectory() as t:
            s = memory.Store(Path(t) / "m", revision_rule=False)
            v, a = s.read()
            _, b = s.read()
            a["boards"]["samsara"] = {}
            b["boards"]["zoox"] = {}
            s.write(v, "W-G", a)
            s.write(v, "W-L", b)                                                 # accepted: nothing errors
            self.assertEqual(set(s.read()[1]["boards"]), {"zoox"})               # samsara is gone

    def test_rule_off_is_refused_on_the_real_memory(self):
        with self.assertRaises(memory.RealMemoryRefused):
            memory.Store(ROOT / "memory", revision_rule=False)


class TestLock(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name) / "memory"
        self.s = memory.Store(self.d, lock_wait_s=0.3)
        self.s.read()

    def tearDown(self):
        self.tmp.cleanup()

    def test_lock_held_by_a_live_process_times_out(self):
        (self.d / ".lock").write_text(json.dumps({"pid": os.getpid(), "worker": "other", "at": "now"}))
        v, doc = self.s.read()
        with self.assertRaises(memory.LockTimeout):
            self.s.write(v, "W-G", doc)

    def test_lock_of_a_dead_process_is_reported_not_broken(self):
        p = subprocess.Popen([sys.executable, "-c", "pass"])
        p.wait()
        (self.d / ".lock").write_text(json.dumps({"pid": p.pid, "worker": "W-L", "at": "then"}))
        v, doc = self.s.read()
        with self.assertRaises(memory.StaleLock) as cm:
            self.s.write(v, "W-G", doc)
        self.assertEqual(cm.exception.holder["pid"], p.pid)
        self.assertTrue((self.d / ".lock").exists())                             # never broken automatically
        self.s.clear_lock(approved_by="Ethan")
        self.assertEqual(self.s.write(v, "W-G", doc), 1)
        self.assertIn("lock_cleared", [w["outcome"] for w in writes(self.d)])


class TestProvenance(unittest.TestCase):
    def test_fact_needs_a_known_kind_and_a_source(self):
        f = memory.fact("Remote - US", "observed", {"file": "raw/x.json.gz", "sha256": "ab"}, "2026-12-06T09:00", "A1", "W-G")
        self.assertEqual(set(f), {"value", "kind", "from", "at", "run", "by"})
        with self.assertRaises(ValueError):
            memory.fact("x", "remembered", {"file": "f"}, "t", "r", "W-G")
        with self.assertRaises(ValueError):
            memory.fact("x", "observed", None, "t", "r", "W-G")

    def test_unsourced_facts_are_found(self):
        doc = memory.empty()
        doc["postings"]["greenhouse:samsara:1"] = {
            "listed": [memory.fact(True, "observed", {"file": "f", "sha256": "s"}, "t", "r", "W-G")],
            "facts": {"location": {"value": "Boston", "kind": "observed"}}}
        missing = memory.unsourced(doc)
        self.assertEqual(missing, ["greenhouse:samsara:1 facts.location"])

    def test_memory_never_stores_a_bare_live_flag(self):
        doc = memory.empty()
        doc["postings"]["k"] = {"live": True}
        self.assertIn("k live", memory.unsourced(doc))


if __name__ == "__main__":
    unittest.main()
