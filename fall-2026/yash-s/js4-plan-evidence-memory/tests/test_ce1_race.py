"""CE1, the counterexample that changed the plan (PLAN.md v1.1, sections 7 and 8).

HELD until PREMORTEM.md is committed: these tests trigger the shared-memory failure on
purpose, so they run only with JS4_CONTENTION=1. Everything happens in a temporary copy,
never in the real memory/ folder.

The race: worker A and worker B both read memory version 1. B opens the file it will lock
and pauses. A takes the lock, writes version 2 (a temp file renamed onto the path), and
releases it. B then takes the lock and checks the version.

- v1.0's design locks memory/postings.json itself and reads the version through that same
  handle. The rename left B's handle on the OLD file, which still says version 1, so B's
  write is accepted and A's update is lost.
- v1.1's design locks memory/postings.lock, a file that is never replaced, and re-reads
  postings.json BY PATH while holding the lock. B sees version 2 and is rejected as stale.
  Its one rebuild then produces version 3 with both workers' facts.
"""
import json
import os
import threading
import unittest

import helpers
import shared_memory as SM

HELD = "held until PREMORTEM.md is committed: run with JS4_CONTENTION=1"


def add_fact(worker):
    def build(doc):
        doc["postings"].setdefault(f"test:{worker}", {"facts": []})["facts"].append({"type": "listed", "by": worker})
        return doc
    return build


def race(store):
    """Both workers read v1; B pauses after opening its lock target; A writes; B continues."""
    b_opened, a_done, results = threading.Event(), threading.Event(), {}

    def worker_b():
        def pause():
            b_opened.set()
            a_done.wait(10)
        results["B"] = store.write(1, add_fact("B"), who="B", hooks={"before_lock": pause})

    tb = threading.Thread(target=worker_b)
    tb.start()
    b_opened.wait(10)
    results["A"] = store.write(1, add_fact("A"), who="A")
    a_done.set()
    tb.join(10)
    return results


@unittest.skipUnless(os.environ.get("JS4_CONTENTION") == "1", HELD)
class CE1Race(unittest.TestCase):
    def test_stable_lock_rejects_the_stale_write_and_one_rebuild_keeps_both(self):
        with helpers.temp_memory() as store:
            r = race(store)
            self.assertTrue(r["A"]["accepted"])
            self.assertFalse(r["B"]["accepted"])
            self.assertEqual((r["B"]["expected"], r["B"]["found"]), (1, 2))
            rebuilt = store.write(r["B"]["found"], add_fact("B"), who="B (rebuild)")
            self.assertTrue(rebuilt["accepted"])
            doc = store.read()
            self.assertEqual(doc["version"], 3)
            self.assertIn("test:A", doc["postings"])
            self.assertIn("test:B", doc["postings"])
            log = [json.loads(x) for x in store.log_path.read_text(encoding="utf-8").splitlines()]
            events = [(e["event"], e.get("who"), e.get("new_version")) for e in log if e.get("store") == "postings"]
            self.assertIn(("rejected", "B", None), events)

    def test_v10_design_loses_an_update(self):
        """v1.0's design, kept as a planted wrong version: this must LOSE A's update."""
        with helpers.temp_memory() as store:
            store.lock_target = lambda: store.current               # v1.0: lock the file that gets replaced
            store.read_for_check = lambda fd: json.loads(os.pread(fd, 1 << 26, 0))  # v1.0: read through that handle
            store.keep_snapshots = False                            # v1.0 had no snapshots (they are v1.1's CE2 fix)
            r = race(store)
            self.assertTrue(r["A"]["accepted"])
            self.assertTrue(r["B"]["accepted"], "v1.0's design wrongly accepts B's stale write")
            doc = store.read()
            self.assertEqual(doc["version"], 2)                     # two writes, both "version 2"
            self.assertNotIn("test:A", doc["postings"])             # A's update is lost
            self.assertIn("test:B", doc["postings"])


if __name__ == "__main__":
    unittest.main()
