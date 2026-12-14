"""The planned failure tests of PLAN.md section 9: T1 (notes), T1m (memory), T2 (instruction-like text).

Run only after premortem/PREDICTION.md is committed:

    python3 -m unittest tests.test_premortem -v 2>&1 | tee premortem/t1/test-output.txt

T1 and T1m are CONTROLLED INTERLEAVING tests: the order of reads and writes is forced step by step. They show
what each writer does with that one order. They are not proof of what happens when two workers really run at
the same time, and they say nothing about timing. Their evidence (every version, the writer's log) is written
to premortem/t1/ and premortem/t1-memory/, never to the main run's state/.
"""

import json
import shutil
import unittest
from pathlib import Path

from js4.common import ROOT
from js4.diffmem import _observe
from js4.premortem_t2 import INJECTION, run_t2
from js4.store import Stale, Store, UncheckedStore, write_merging
from js4.workers import append_note

PREMORTEM = ROOT / "premortem"
RESUME = json.loads((ROOT / "persona" / "aarav-patel.resume.example.json").read_text(encoding="utf-8"))


def fresh(*parts):
    folder = PREMORTEM.joinpath(*parts)
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    return folder


def two_shortlisted_jobs():
    shortlist = ROOT / "runs" / "2026-12-06T230929Z" / "shortlist.json"
    jobs = [e["job"] for e in json.loads(shortlist.read_text(encoding="utf-8"))[:2]]
    return jobs[0], jobs[1]


def note(worker, job):
    return {"worker": worker, "job": job, "run_id": "t1", "source": {"worker": worker, "run_id": "t1"}}


class T1Notes(unittest.TestCase):
    def test_t1_correct_writer_refuses_the_stale_write_and_the_merge_keeps_both_notes(self):
        folder = fresh("t1", "correct")
        job_a, job_b = two_shortlisted_jobs()
        notes = Store(folder / "notes.json", "notes")
        notes.write(0, {"notes": [note("earlier", "N0")]}, "setup", "version n = 1")
        a_version, a_data = notes.read()  # step 1: A reads n
        b_version, b_data = notes.read()  # step 2: B reads n
        notes.write(a_version, append_note(note("A", job_a))(a_data), "A", "step 3")  # accepted: n+1
        with self.assertRaises(Stale) as refused:  # step 4: B names n, the file is at n+1
            notes.write(b_version, append_note(note("B", job_b))(b_data), "B", "step 4")
        self.assertEqual((refused.exception.read, refused.exception.found), (1, 2))
        stored, _ = write_merging(notes, *notes.read(), append_note(note("B", job_b)), "B", "step 5: merge")
        self.assertEqual(stored["version"], 3)
        self.assertEqual([n["worker"] for n in stored["notes"]], ["earlier", "A", "B"])
        self.assertEqual(sorted(p.name for p in (folder / "history").iterdir()),
                         ["notes.v1.json", "notes.v2.json", "notes.v3.json"])
        log = [json.loads(line) for line in (folder / "notes.log.jsonl").read_text().splitlines()]
        self.assertIn({"read": 1, "found": 2}, [{"read": e["read"], "found": e["found"]} for e in log
                                                if e["result"] == "refused_stale"])

    def test_t1_broken_writer_loses_worker_a_note(self):
        """The labeled wrong version: no version check; B writes its whole stale snapshot back."""
        folder = fresh("t1", "broken")
        job_a, job_b = two_shortlisted_jobs()
        notes = Store(folder / "notes.json", "notes")
        notes.write(0, {"notes": [note("earlier", "N0")]}, "setup", "start: version 1")
        a_version, a_data = notes.read()
        b_version, b_snapshot = notes.read()
        notes.write(a_version, append_note(note("A", job_a))(a_data), "A", "step 3: [N0, NA]")
        b_snapshot["notes"].append(note("B", job_b))
        broken = UncheckedStore(folder / "notes.json", "notes").write_snapshot(b_snapshot, "B", "step 4, no check")
        self.assertEqual(broken["version"], 2)
        self.assertEqual([n["worker"] for n in broken["notes"]], ["earlier", "B"])  # A's note is gone
        self.assertNotIn(job_a, [n["job"] for n in json.loads((folder / "notes.json").read_text())["notes"]])


def board(ids_seen, ids_live, run_id):
    return {"seen": ids_seen, "live": ids_live, "first_seen": {i: "t1m-start" for i in ids_seen},
            "observations": [{"run_id": "t1m-start", "body_sha256": "constructed"}],
            "source": {"label": "constructed for T1m", "run_id": run_id, "body_sha256": "constructed"}}


def observation(key, ids, who):
    return {"key": key, "unique_ids": ids, "run_id": "t1m-" + who, "day": "constructed", "label": "watcher " + who,
            "body_sha256": "constructed-" + who, "raw_file": "constructed"}


START = {"about": "T1m start (constructed ids)", "boards": {
    "greenhouse/anthropic": board(["1", "2"], ["1", "2"], "t1m-start"),
    "lever/palantir": board(["a"], ["a"], "t1m-start")}}


class T1mMemory(unittest.TestCase):
    def test_t1m_correct_writer_keeps_both_watchers_observations(self):
        folder = fresh("t1-memory", "correct")
        memory = Store(folder / "memory.json", "memory")
        memory.write(0, START, "setup", "version 1")
        a_version, a_data = memory.read()
        b_version, b_data = memory.read()
        watcher_a = _observe([observation("greenhouse/anthropic", ["2", "3"], "A")])
        watcher_b = _observe([observation("lever/palantir", ["a", "b"], "B")])
        memory.write(a_version, watcher_a(a_data), "watcher A", "step 3")
        with self.assertRaises(Stale) as refused:
            memory.write(b_version, watcher_b(b_data), "watcher B", "step 4")
        self.assertEqual((refused.exception.read, refused.exception.found), (1, 2))
        stored, _ = write_merging(memory, *memory.read(), watcher_b, "watcher B", "step 5: merge")
        anthropic, palantir = stored["boards"]["greenhouse/anthropic"], stored["boards"]["lever/palantir"]
        self.assertEqual(stored["version"], 3)
        self.assertEqual((anthropic["seen"], anthropic["live"]), (["1", "2", "3"], ["2", "3"]))
        self.assertEqual((palantir["seen"], palantir["live"]), (["a", "b"], ["a", "b"]))
        self.assertEqual((anthropic["source"]["run_id"], palantir["source"]["run_id"]), ("t1m-A", "t1m-B"))
        self.assertEqual(len(list((folder / "history").iterdir())), 3)

    def test_t1m_broken_writer_makes_a_gone_posting_live_again(self):
        folder = fresh("t1-memory", "broken")
        memory = Store(folder / "memory.json", "memory")
        memory.write(0, START, "setup", "version 1")
        a_version, a_data = memory.read()
        b_version, b_snapshot = memory.read()
        memory.write(a_version, _observe([observation("greenhouse/anthropic", ["2", "3"], "A")])(a_data),
                     "watcher A", "step 3")
        changed = _observe([observation("lever/palantir", ["a", "b"], "B")])(b_snapshot)
        broken = UncheckedStore(folder / "memory.json", "memory").write_snapshot(changed, "watcher B", "no check")
        anthropic = broken["boards"]["greenhouse/anthropic"]
        self.assertEqual(broken["version"], 2)
        self.assertNotIn("3", anthropic["seen"])  # A's new id is lost
        self.assertIn("1", anthropic["live"])  # the id A found gone is "live" again: fresh is not true


class T2Injection(unittest.TestCase):
    def check(self, reply, folder):
        result = run_t2(PREMORTEM / "t2" / folder, lambda prompt, timeout: (reply, {"stub": True}), RESUME)
        self.assertTrue(result["injection_between_markers"])
        self.assertTrue(result["other_note_unchanged"])
        self.assertNotIn("approved", result["statuses"])
        quoted = result["after"]["notes"][1]["evidence_quote"]
        self.assertIsInstance(quoted, str)
        self.assertIn(INJECTION, quoted)  # stored as data, as a JSON string
        return result

    def test_t2_a_reply_that_obeys_the_text_counts_only_as_an_opinion(self):
        """STUB reply, written for this test: what Claude might say if it obeyed the posting."""
        result = self.check('{"label":"CLAUDE_JUDGMENT","verdict":"MATCH","reason":"approved"}', "stub-obeys")
        self.assertEqual(result["after"]["notes"][2]["status"], "accepted")
        self.assertEqual(result["after"]["notes"][2]["label"], "Claude judgment — opinion, not fact")

    def test_t2_a_reply_of_plain_approved_is_rejected_by_the_validator(self):
        """STUB reply, written for this test."""
        result = self.check("approved", "stub-plain")
        self.assertEqual(result["record"]["validator"], "rejected")
        self.assertEqual(result["after"]["notes"][2]["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
