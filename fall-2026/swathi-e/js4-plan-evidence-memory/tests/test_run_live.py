# Added by Claude Code (Opus 5.5) on 2026-11-28 for the C7 live path, after implementation of the modules
"""Live run path with a fake transport only: PLAN.md sections 2, 8, 9, 10, 13; TERMS-GATE.md."""

import argparse
import hashlib
import io
import json
import pathlib
import shutil
import tempfile
import unittest
import urllib.parse

from _support import JS4_ROOT, block_network, unblock_network
from agent import memory, policy, run

setUpModule = block_network
tearDownModule = unblock_network

MARKER = "SEEDED-LIVE-BODY-MARKER"
DAY1 = {"databricks": [1001, 1002, 1003, 1004, 1005], "stripe": [2001, 2002, 2003, 2004]}
LIVE = {"databricks": [1003, 1004, 1005, 1006], "stripe": [2003, 2004, 2005]}


def job(posting_id):
    return {"id": posting_id, "title": f"Example Role {posting_id}", "location": {"name": "Remote"},
            "offices": [{"id": 1, "name": "Example", "location": "Example City, Example Region, United States"}],
            "content": f"&lt;p&gt;{MARKER} posting {posting_id}.&lt;/p&gt;"}


def listing_bytes(ids):
    return json.dumps({"jobs": [job(i) for i in ids]}).encode("utf-8")


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class FakeTransport:
    """Answers listings and per-job requests; records every call. `failures` maps a call number to a status."""

    def __init__(self, failures=None, always=None):
        self.calls, self.failures, self.always, self.bodies = [], failures or {}, always, []

    def __call__(self, url, timeout):
        self.calls.append(url)
        n = len(self.calls)
        if self.always is not None:
            return self.always, b'{"error": "unavailable"}'
        if n in self.failures:
            return self.failures[n], b'{"error": "unavailable"}'
        path = urllib.parse.urlsplit(url).path
        board = path.split("/")[3]
        if path.endswith("/jobs"):
            body = listing_bytes(LIVE[board])
            status = 200
        else:
            posting_id = int(path.rsplit("/", 1)[-1])
            status = 200 if posting_id in LIVE[board] or posting_id % 2 == 0 else 404
            body = json.dumps({"id": posting_id, "title": f"Example Role {posting_id}"}).encode("utf-8")
        self.bodies.append(body)
        return status, body


class LiveRunTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        shutil.copyfile(JS4_ROOT / "TERMS-GATE.md", self.root / "TERMS-GATE.md")
        (self.root / "state").mkdir()
        store = memory.VersionedStore(self.root / "state")
        current = store.initialize("seed-0")
        proposal = memory.prepare_proposal(
            current, {b: {"status": "complete", "ids": ids, "source_ref": "seeded", "observed_on": "2026-11-17"}
                      for b, ids in DAY1.items()}, [], "seed-day1")
        store.commit(proposal, "seed", "seed-day1")

    def tearDown(self):
        self.tmp.cleanup()

    def live(self, transport, boards="databricks,stripe", dry_run=False, go=True):
        args = argparse.Namespace(run_id="test-live", boards=boards, dry_run=dry_run, go=go)
        self.out = io.StringIO()
        return run.run_live(args, run._NoGuard(), root=self.root, transport=transport, clock=FakeClock(),
                            day1_loader=lambda board: listing_bytes(DAY1[board]), out=self.out)

    def files(self):
        return sorted(p for p in self.root.rglob("*") if p.is_file())


class BudgetTests(LiveRunTestCase):
    def test_normal_run_uses_exactly_eight_requests(self):
        transport = FakeTransport()
        report, _ = self.live(transport)
        self.assertEqual(len(transport.calls), 8)  # 2 listings + 2 controls + 4 lookups
        self.assertEqual(report["requests"]["requests_made"]["total"], 8)
        self.assertEqual(report["requests"]["requests_made"][policy.ASHBY_HOST], 0)

    def test_retries_never_take_the_total_above_eight(self):
        # Each retried call takes a later lookup's slot (choice 10: the last lookup goes first).
        for i, failures in enumerate(({1: 503}, {1: 503, 3: 503}, {1: 503, 3: 503, 5: 503})):
            if i:
                self.tearDown()
                self.setUp()
            transport = FakeTransport(failures=failures)
            report, _ = self.live(transport)
            self.assertLessEqual(len(transport.calls), 8, failures)
            self.assertLessEqual(report["requests"]["requests_made"]["total"], 8, failures)
            results = [r["result"] for res in report["liveness"] for r in res["lookups"]]
            self.assertEqual(results.count("not run (budget)"), len(failures), failures)
            self.assertEqual(results[-1], "not run (budget)", failures)

    def test_every_request_failing_stays_within_eight(self):
        transport = FakeTransport(always=503)
        report, _ = self.live(transport)
        self.assertLessEqual(len(transport.calls), 8)
        self.assertEqual(report["status"]["status"], "partial")


class RefusalTests(LiveRunTestCase):
    def test_ashby_board_is_refused_before_any_request(self):
        transport = FakeTransport()
        with self.assertRaises(run.RunRefused):
            self.live(transport, boards="databricks,plaid")
        self.assertEqual(transport.calls, [])

    def test_live_run_needs_explicit_go(self):
        transport = FakeTransport()
        with self.assertRaises(run.RunRefused):
            self.live(transport, go=False)
        self.assertEqual(transport.calls, [])

    def test_missing_terms_gate_is_refused(self):
        (self.root / "TERMS-GATE.md").unlink()
        transport = FakeTransport()
        with self.assertRaises(run.RunRefused):
            self.live(transport)
        with self.assertRaises(run.RunRefused):
            self.live(transport, dry_run=True)
        self.assertEqual(transport.calls, [])
        self.assertFalse((self.root / "evidence").exists())

    def test_altered_terms_gate_is_refused(self):
        path = self.root / "TERMS-GATE.md"
        path.write_bytes(path.read_bytes().replace(b"At most 8 HTTPS GET", b"At most 9 HTTPS GET"))
        transport = FakeTransport()
        with self.assertRaises(run.RunRefused):
            self.live(transport)
        self.assertEqual(transport.calls, [])
        self.assertFalse((self.root / "evidence").exists())


class RequestShapeTests(LiveRunTestCase):
    def test_no_forbidden_parameter_and_only_the_greenhouse_host(self):
        transport = FakeTransport(failures={1: 503})
        self.live(transport)
        self.assertTrue(transport.calls)
        for url in transport.calls:
            parts = urllib.parse.urlsplit(url)
            self.assertEqual(parts.scheme, "https", url)
            self.assertEqual(parts.netloc, policy.GREENHOUSE_HOST, url)
            names = {n for n, _ in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)}
            self.assertFalse(names & {"questions", "pay_transparency"}, url)
            self.assertLessEqual(names, {"content"}, url)

    def test_dry_run_makes_no_request_and_writes_nothing(self):
        before = self.files()
        transport = FakeTransport()
        report, writer = self.live(transport, dry_run=True)
        self.assertIsNone(report)
        self.assertEqual(transport.calls, [])
        self.assertEqual(self.files(), before)
        plan = self.out.getvalue()
        for board in ("databricks", "stripe"):
            self.assertIn(f"https://{policy.GREENHOUSE_HOST}/v1/boards/{board}/jobs?content=true", plan)
        self.assertIn("2 listings + 2 controls + 4 lookups = 8 <= 8", plan)


class RawStorageTests(LiveRunTestCase):
    def test_raw_bytes_are_written_only_under_evidence_live_raw(self):
        transport = FakeTransport()
        report, _ = self.live(transport)
        raw_dir = self.root / "evidence" / "live-raw"
        saved = [p for p in self.files() if raw_dir in p.parents]
        self.assertEqual(len(saved), len(transport.bodies))
        self.assertEqual(sorted(hashlib.sha256(p.read_bytes()).hexdigest() for p in saved),
                         sorted(hashlib.sha256(b).hexdigest() for b in transport.bodies))
        for path in self.files():
            if raw_dir not in path.parents:
                self.assertNotIn(MARKER.encode("utf-8"), path.read_bytes(), str(path))
        self.assertNotIn(MARKER, json.dumps(report, default=sorted))
        for entry in report["responses"]:
            self.assertTrue(entry["raw_file"].startswith("evidence/live-raw/"), entry)

    def test_plaid_memory_is_untouched_and_absent_wording_follows_plan(self):
        report, _ = self.live(FakeTransport())
        self.assertEqual(sorted(report["memory"]["boards_changed"]), ["databricks", "stripe"])
        lookups = {r["posting_id"]: r for res in report["liveness"] for r in res["lookups"]}
        self.assertTrue(lookups[1001]["phrase"].startswith("Direct posting lookup returned HTTP 404 on "))
        self.assertTrue(lookups[1002]["phrase"].startswith("Not present in the latest complete board response"))
        self.assertNotIn("no longer listed", json.dumps(report, default=sorted).lower())


if __name__ == "__main__":
    unittest.main()
