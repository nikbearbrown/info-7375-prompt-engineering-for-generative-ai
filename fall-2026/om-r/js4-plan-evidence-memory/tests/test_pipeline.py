"""Offline end-to-end: two CONSTRUCTED collections (JS2's FakeFetch through
JS2's real loop) processed by the pipeline. Written after js4/pipeline.py."""
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from js4 import collect, deps, pipeline


def gh(*jobs):
    return json.dumps({"jobs": [{"id": i, "title": t, "absolute_url": f"https://example.invalid/{i}",
                                 "content": c, "location": {"name": "Remote"}} for i, t, c in jobs]}).encode()


AI = "&lt;p&gt;Python, RAG and LLM work. Remote.&lt;/p&gt;"


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for d in ("evidence", "state", "logs"):
            (self.root / d).mkdir()
        self.f = deps.js2_fakes()

    def tearDown(self):
        self.tmp.cleanup()

    def run_collect(self, gitlab_jobs, when, palantir=None):
        routes = {"/boards/gitlab/": gh(*gitlab_jobs), "/boards/stripe/": gh(),
                  "/postings/palantir": palantir if palantir is not None else self.f.lever_body()}
        loop = deps.js2_loop()
        rep = loop.run(collect.BOARDS, root=self.root, fetch=self.f.FakeFetch(routes),
                       approved_new_boards=set(collect.BOARDS), now=when)
        return self.root / rep["log_file"]

    def test_two_runs_version_and_gone(self):
        r1 = self.run_collect([(1, "AI Engineer", AI), (2, "Writer", "&lt;p&gt;words&lt;/p&gt;")],
                              datetime(2026, 1, 1, tzinfo=timezone.utc))
        out1 = pipeline.process(r1, self.root, "R1", root=self.root, env={})
        self.assertIsNone(out1["stopped"], out1.get("stopped"))
        self.assertEqual((out1["memory_version_read"], out1["memory_version_written"]), (0, 1))
        self.assertEqual(out1["filter_summary"]["relevant"], 1)
        r2 = self.run_collect([(1, "AI Engineer", AI), (3, "New", "&lt;p&gt;x&lt;/p&gt;")],
                              datetime(2026, 1, 2, tzinfo=timezone.utc))
        out2 = pipeline.process(r2, self.root, "R2", root=self.root, env={})
        self.assertEqual(out2["memory_version_written"], 2)
        self.assertEqual(out2["check_counts"]["live:gone"], 1)
        mem = json.loads((self.root / "state" / "memory.json").read_text())
        self.assertEqual(mem["postings"]["gitlab:2"]["status"], "gone")
        self.assertEqual(mem["postings"]["gitlab:2"]["status_source"]["run"], "R2")
        judg = json.loads((self.root / out2["judgment_file"]).read_text())
        self.assertTrue(judg["blocked_on_key"])

    def test_stale_write_between_s3_and_s5_stops_without_writing(self):
        r1 = self.run_collect([(1, "AI Engineer", AI)], datetime(2026, 1, 1, tzinfo=timezone.utc))
        pipeline.process(r1, self.root, "R1", root=self.root, env={})
        r2 = self.run_collect([(1, "AI Engineer", AI)], datetime(2026, 1, 2, tzinfo=timezone.utc))
        store = pipeline.memory_store(self.root)

        def someone_else_writes():
            v, d = store.read()
            store.write({k: x for k, x in d.items() if k not in ("version",)}, expected_version=v, writer="intruder")

        out = pipeline.process(r2, self.root, "R2", root=self.root, env={}, _before_s5=someone_else_writes)
        self.assertEqual(out["stopped"]["stopped_at_edge"], "S5")
        self.assertEqual((out["stopped"]["expected_version"], out["stopped"]["actual_version"]), (1, 2))
        self.assertEqual(store.read()[1]["written_by"], "intruder")
        self.assertTrue((self.root / "logs" / "stopped_R2.json").exists())

    def test_failed_edge_stops_before_any_memory_write(self):
        bad = self.root / "logs" / "run_bad.json"
        bad.write_text(json.dumps({"exit": "error", "boards": {}}))
        out = pipeline.process(bad, self.root, "BAD", root=self.root, env={})
        self.assertEqual(out["stopped"]["stopped_at_edge"], "S1->S2")
        self.assertFalse((self.root / "state" / "memory.json").exists())

    def test_tampered_evidence_stops_at_s1_s3(self):
        r1 = self.run_collect([(1, "AI Engineer", AI)], datetime(2026, 1, 1, tzinfo=timezone.utc))
        ev = next((self.root / "evidence").glob("gitlab_*.json"))

        def tamper():
            ev.write_bytes(ev.read_bytes() + b" ")
        from unittest import mock
        real = pipeline.edges.evidence_unchanged

        def hooked(edge, *a):
            if edge == "S1->S3":
                tamper()
            return real(edge, *a)
        with mock.patch.object(pipeline.edges, "evidence_unchanged", hooked):
            out = pipeline.process(r1, self.root, "R1", root=self.root, env={})
        self.assertEqual(out["stopped"]["stopped_at_edge"], "S1->S3")
