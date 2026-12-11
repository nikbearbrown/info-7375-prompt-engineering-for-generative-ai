"""Versioned shared memory (PLAN.md section 7). Written before agent/memory.py existed."""

import json
import tempfile
import unittest
from pathlib import Path

from agent.memory import Store, StaleWrite, fact, check_sources


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "state"
        self.store = Store(self.dir, name="seen")

    def tearDown(self):
        self.tmp.cleanup()


class EmptyStore(Base):
    def test_first_read_is_version_zero(self):
        v, data = self.store.read()
        self.assertEqual(v, 0)
        self.assertEqual(data, {})

    def test_reading_writes_nothing(self):
        self.store.read()
        self.assertFalse((self.dir / "seen.json").exists())


class CompareAndSwap(Base):
    def test_write_increments_version_and_keeps_history(self):
        v = self.store.write({"a": 1}, expected_version=0, writer="t")
        self.assertEqual(v, 1)
        v2 = self.store.write({"a": 2}, expected_version=1, writer="t")
        self.assertEqual(v2, 2)
        self.assertEqual(json.loads((self.dir / "history" / "seen-v0001.json").read_text())["data"], {"a": 1})
        self.assertEqual(json.loads((self.dir / "history" / "seen-v0002.json").read_text())["data"], {"a": 2})
        self.assertEqual(self.store.read(), (2, {"a": 2}))

    def test_stale_write_is_rejected_and_logged(self):
        self.store.write({"a": 1}, expected_version=0, writer="A")
        with self.assertRaises(StaleWrite) as cm:
            self.store.write({"b": 1}, expected_version=0, writer="B")
        self.assertEqual((cm.exception.expected, cm.exception.actual), (0, 1))
        self.assertEqual(self.store.read(), (1, {"a": 1}))       # B did not overwrite A
        rej = [json.loads(l) for l in (self.dir / "rejections.jsonl").read_text().splitlines()]
        self.assertEqual(len(rej), 1)
        self.assertEqual((rej[0]["writer"], rej[0]["expected"], rej[0]["actual"]), ("B", 0, 1))

    def test_history_count_matches_version(self):
        for i in range(3):
            self.store.write({"i": i}, expected_version=i, writer="t")
        self.assertEqual(len(list((self.dir / "history").glob("seen-v*.json"))), 3)
        self.assertEqual(self.store.read()[0], 3)

    def test_held_lock_blocks_a_write(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "seen.lock").write_text("someone else")
        with self.assertRaises(StaleWrite):
            self.store.write({"a": 1}, expected_version=0, writer="t", lock_wait=0.2)
        self.assertEqual(self.store.read()[0], 0)

    def test_unsafe_write_exists_only_for_the_premortem_and_loses_data(self):
        # The test-only path with no version check: shows what CAS prevents.
        self.store.write({"a": 1}, expected_version=0, writer="A")
        self.store.write_unchecked({"b": 1}, writer="B")
        self.assertEqual(self.store.read()[1], {"b": 1})


class Sources(unittest.TestCase):
    def test_fact_needs_a_source(self):
        with self.assertRaises(ValueError):
            fact("live", source="", observed_at="2026-11-29T00:00:00Z")

    def test_fact_shape(self):
        f = fact("Remote US", source="seed/run-x/raw/02-affirm-a1.json", observed_at="2026-11-23T18:54:25Z")
        self.assertEqual(f, {"value": "Remote US", "source": "seed/run-x/raw/02-affirm-a1.json",
                             "observed_at": "2026-11-23T18:54:25Z"})

    def test_check_sources_finds_unlabeled_facts(self):
        postings = {
            "affirm:1": {"title": fact("SWE", "s", "t"), "status": {"value": "listed"}},
        }
        self.assertEqual(check_sources(postings), ["affirm:1.status"])


if __name__ == "__main__":
    unittest.main()
