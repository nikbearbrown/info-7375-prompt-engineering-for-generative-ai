"""Two workers, one notes file (js4/notes.py). In-process; the real
two-process race is tools/notes_race.py."""
import json
import tempfile
import unittest
from pathlib import Path

from js4 import notes, store
from js4.permissions import WritePolicy

P = [{"board": "gitlab", "id": 1, "title": "AI Engineer", "url": None,
      "content": "&lt;p&gt;Python, RAG and LLM.&lt;/p&gt;", "meta": {}},
     {"board": "gitlab", "id": 2, "title": "Writer", "url": None, "content": "&lt;p&gt;words&lt;/p&gt;", "meta": {}}]
SRC = {"run": "R", "at": "2026-01-01T00:00:00+00:00"}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for d in ("evidence", "state", "logs"):
            (self.root / d).mkdir()
        self.s = notes.notes_store(self.root)

    def tearDown(self):
        self.tmp.cleanup()


class Entries(Base):
    def test_worker_a_is_the_js3_filter_record(self):
        e = dict(notes.worker_a_entries(P, SRC))
        self.assertEqual(e["gitlab:1"]["kind"], "record")
        self.assertEqual(e["gitlab:1"]["conclusion"], "relevant")
        self.assertEqual(e["gitlab:2"]["conclusion"], "rejected")
        self.assertTrue(e["gitlab:2"]["reasons"])
        self.assertEqual(e["gitlab:1"]["source"]["worker"], "A")

    def test_worker_b_without_key_is_blocked_and_calls_nothing(self):
        e = dict(notes.worker_b_entries(P, SRC, env={}))
        self.assertEqual({x["status"] for x in e.values()}, {"blocked_on_key"})
        self.assertEqual({x["kind"] for x in e.values()}, {"judgment"})
        self.assertIsNone(e["gitlab:1"]["conclusion"])


class Writes(Base):
    def test_each_worker_writes_only_its_own_slot(self):
        notes.write_notes(self.s, "A", notes.worker_a_entries(P, SRC))
        notes.write_notes(self.s, "B", notes.worker_b_entries(P, SRC, env={}))
        v, d = self.s.read()
        self.assertEqual(v, 2)
        self.assertEqual(set(d["notes"]["gitlab:1"]), {"A", "B"})

    def test_stale_write_reapplies_own_slot_once_and_keeps_other_worker(self):
        a, b = notes.worker_a_entries(P, SRC), notes.worker_b_entries(P, SRC, env={})
        # B reads v0 ... then A writes (v1) before B writes.
        fired = []

        def a_writes_once():  # interferes on B's FIRST attempt only
            if not fired:
                fired.append(1)
                notes.write_notes(self.s, "A", a)

        out = notes.write_notes(self.s, "B", b, _after_read=a_writes_once)
        self.assertEqual(out["attempts"], 2)
        self.assertEqual(out["rejections"], 1)
        v, d = self.s.read()
        self.assertEqual(v, 2)
        for k in ("gitlab:1", "gitlab:2"):
            self.assertEqual(set(d["notes"][k]), {"A", "B"}, k)

    def test_second_rejection_stops_and_reports(self):
        a = notes.worker_a_entries(P, SRC)
        intr = lambda: notes.write_notes(self.s, "A", a)  # noqa: E731 - interferes on EVERY attempt
        with self.assertRaises(notes.NotesWriteFailed) as cm:
            notes.write_notes(self.s, "B", notes.worker_b_entries(P, SRC, env={}), _after_read=intr)
        self.assertEqual(cm.exception.rejections, 2)

    def test_stale_store_rejects_the_naive_path_too_when_it_sees_it(self):
        with self.assertRaises(store.StaleWrite):
            self.s.write({"notes": {}}, expected_version=5, writer="x")


class WorkerBKeyPath(Base):
    """The [key] path, exercised offline with a CONSTRUCTED fake client so the
    morning run doesn't crash on plumbing. No real judgment is claimed."""

    def test_judgment_entries_from_fake_client(self):
        from tests.fake_anthropic import FakeClient
        ans = json.dumps({"verdict": "relevant", "claims": [
            {"claim": "mentions Python", "quote": "Python, RAG and LLM.", "contradicted_by": None}]})
        e = dict(notes.worker_b_entries(P[:1], SRC, env={}, client=FakeClient([ans]),
                                        transcript_dir=self.root / "logs" / "t"))
        b = e["gitlab:1"]
        self.assertEqual((b["status"], b["conclusion"]), ("ok", "relevant"))
        self.assertEqual(b["claims"][0]["label"], "supported")
        self.assertTrue(Path(b["source"]["transcript"]).exists())
