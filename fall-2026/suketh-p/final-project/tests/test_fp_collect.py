"""The capture command (plan Task 4), written before fineprint/collect.py existed.

Every board response here is CONSTRUCTED (tests/fakes.py), every approval is a SIMULATED
approval fixture, and the fake transport stands in for jobwatch.net.https_get: nothing is sent.
Times come from a fake clock, so each capture time is known before the run."""

import contextlib
import datetime as dt
import gzip
import hashlib
import io
import json
import unittest
from unittest import mock

from fineprint import collect as collect_module
from fineprint.__main__ import main
from fineprint.boards import CAPTURE_BOARDS, Board
from fineprint.collect import collect
from fineprint.policy import NetworkApproval
from jobwatch import corpus
from tests.fakes import (ANTHROPIC_URL, DATABRICKS_URL, GH_404_BODY, LINEAR_URL, FakeClock, FakeTransport,
                         Project, Reply, ashby, ashby_job, ashby_url_key, gh_job, greenhouse)

ANTHROPIC = Board("greenhouse", "anthropic")
DATABRICKS = Board("greenhouse", "databricks")
LINEAR = Board("ashby", "linear")
UUID_A = "6f1e2d3c-4b5a-4c6d-8e7f-0a1b2c3d4e5f"
UUID_B = "0b9a8c7d-6e5f-4a3b-9c2d-1e0f9a8b7c6d"
START = dt.datetime(2026, 12, 13, 15, 0, 0, tzinfo=dt.timezone.utc)
ENTRY_FIELDS = {"board", "url", "status", "outcome", "count", "raw", "sha256", "reason"}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def ok(board):
    """A usable 200 answer with two postings, in the board's own format."""
    if board.ats == "ashby":
        return Reply(body=ashby(ashby_job(UUID_A, board=board.slug), ashby_job(UUID_B, "ML Engineer", board=board.slug)))
    return Reply(body=greenhouse(gh_job(101, "Software Engineer, Inference"), gh_job(202)))


class FakeTime:
    """The fake clock, a wall clock that follows it, and a sleep that moves it. `log` records each
    request and each wait in order."""

    def __init__(self):
        self.clock = FakeClock()
        self.log = []

    def wall(self):
        return (START + dt.timedelta(seconds=self.clock() - 1000.0)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def sleep(self, seconds):
        self.log.append(("sleep", seconds))
        self.clock.advance(seconds)


class CollectTestCase(unittest.TestCase):
    def setUp(self):
        self.project = Project()
        self.addCleanup(self.project.cleanup)
        self.root = self.project.root
        self.run_dir = self.root / "runs" / "R1"
        self.time = FakeTime()

    def get(self, url, deadline):
        self.time.log.append(("get", url))
        return self.transport(url, deadline)

    def collect(self, script, boards, approval="R1:10", run_id="R1"):
        self.transport = FakeTransport(self.time.clock, script)
        return collect(run_id, boards, self.root, NetworkApproval.parse(approval) if approval else None,
                       get=self.get, clock=self.time.clock, sleep=self.time.sleep, wall=self.time.wall)

    def entry(self, result, board):
        [found] = [e for e in result["boards"] if e["board"] == board.name]
        return found

    def requests(self):
        trace = json.loads((self.run_dir / "trace.json").read_text(encoding="utf-8"))
        return [e for e in trace["events"] if e["event"] == "request"]


class CollectTest(CollectTestCase):
    def test_collect_writes_what_corpus_reads(self):
        script = {ANTHROPIC_URL: ok(ANTHROPIC), LINEAR_URL: ok(LINEAR)}
        result = self.collect(script, [ANTHROPIC, LINEAR])
        self.assertEqual(result["exit"], "finished")

        items, boards = corpus.load(self.run_dir)
        self.assertEqual({(i.board, i.key, i.captured_at) for i in items}, {
            ("greenhouse/anthropic", "101", "2026-12-13T15:00:00Z"),
            ("greenhouse/anthropic", "202", "2026-12-13T15:00:00Z"),
            ("ashby/linear", ashby_url_key(UUID_A), "2026-12-13T15:00:01Z"),
            ("ashby/linear", ashby_url_key(UUID_B), "2026-12-13T15:00:01Z"),
        })
        self.assertEqual([(b["board"], b["count"]) for b in boards], [("greenhouse/anthropic", 2), ("ashby/linear", 2)])

        for event, board in zip(self.requests(), (ANTHROPIC, LINEAR)):
            body = gzip.decompress((self.run_dir / event["raw"]).read_bytes())
            self.assertEqual(body, script[board.url].body)
            self.assertEqual(sha256(body), event["sha256"])
            entry = self.entry(result, board)
            self.assertEqual(set(entry), ENTRY_FIELDS)
            self.assertEqual((entry["status"], entry["outcome"], entry["count"], entry["raw"], entry["sha256"]),
                             (200, "usable", 2, f"raw/{board.ats}-{board.slug}.body.gz", event["sha256"]))
        self.assertTrue((self.run_dir / "results.md").is_file())

    def test_failed_board_recorded_and_others_continue(self):
        result = self.collect({ANTHROPIC_URL: Reply(status=404, body=GH_404_BODY), LINEAR_URL: ok(LINEAR)},
                              [ANTHROPIC, LINEAR])
        self.assertEqual(result["exit"], "incomplete")
        failed = self.entry(result, ANTHROPIC)
        self.assertEqual((failed["status"], failed["outcome"], failed["reason"], failed["raw"], failed["count"]),
                         (404, "failed", "HTTP 404", None, None))
        self.assertFalse((self.run_dir / "raw" / "greenhouse-anthropic.body.gz").exists())

        items, boards = corpus.load(self.run_dir)
        self.assertEqual({(i.board, i.key) for i in items},
                         {("ashby/linear", ashby_url_key(UUID_A)), ("ashby/linear", ashby_url_key(UUID_B))})
        self.assertEqual([(b["board"], b["count"], b["failure"]) for b in boards],
                         [("greenhouse/anthropic", None, "HTTP 404"), ("ashby/linear", 2, None)])
        self.assertEqual(self.transport.urls(), [ANTHROPIC_URL, LINEAR_URL])   # each board once: no retry

    def test_redirect_timeout_and_bad_json_are_failures(self):
        script = {ANTHROPIC_URL: Reply(status=302, location="https://example.com/moved"),
                  DATABRICKS_URL: Reply(body=greenhouse(gh_job(1)), seconds=30.0),   # past the 10 s request budget
                  LINEAR_URL: Reply(body=b"not json")}
        result = self.collect(script, [ANTHROPIC, DATABRICKS, LINEAR])
        self.assertEqual({e["board"]: (e["outcome"], e["reason"]) for e in result["boards"]},
                         {"greenhouse/anthropic": ("failed", "HTTP 302"),
                          "greenhouse/databricks": ("failed", "timeout"),
                          "ashby/linear": ("failed", "unusable payload")})
        # The redirect was not followed, nothing was retried, and each request had 10 s in all.
        self.assertEqual(self.transport.urls(), [ANTHROPIC_URL, DATABRICKS_URL, LINEAR_URL])
        self.assertEqual([c["deadline"] - c["started"] for c in self.transport.calls], [10.0, 10.0, 10.0])
        # The unusable payload was saved and hashed before it was read.
        linear = self.entry(result, LINEAR)
        self.assertEqual(gzip.decompress((self.run_dir / linear["raw"]).read_bytes()), b"not json")
        self.assertEqual(linear["sha256"], sha256(b"not json"))
        # Claude Code's call (JS5's run exits): no usable board makes the run an error.
        self.assertEqual(result["exit"], "error")

    def test_existing_run_id_refused(self):
        self.run_dir.mkdir(parents=True)
        (self.run_dir / "earlier.txt").write_text("an earlier run's evidence", encoding="utf-8")
        result = self.collect({ANTHROPIC_URL: ok(ANTHROPIC)}, [ANTHROPIC])
        self.assertEqual(result["exit"], "error")
        self.assertIn("runs/R1 already exists", result["reason"])
        self.assertEqual(self.transport.calls, [])
        self.assertEqual([p.name for p in self.run_dir.iterdir()], ["earlier.txt"])

    def test_no_approval_no_request(self):
        for approval, rule in ((None, "approval"), ("R2:5", "run")):
            with self.subTest(approval=approval):
                result = self.collect({ANTHROPIC_URL: ok(ANTHROPIC)}, [ANTHROPIC], approval=approval)
                self.assertEqual(result["exit"], "error")
                self.assertIn(f"refused by the permission policy ({rule})", result["reason"])
                self.assertEqual(self.transport.calls, [])
                self.assertFalse((self.root / "runs").exists())

    def test_limit_stops_with_budget_exhausted(self):
        boards = [ANTHROPIC, DATABRICKS, LINEAR]
        result = self.collect({b.url: ok(b) for b in boards}, boards, approval="R1:2")
        self.assertEqual(self.transport.urls(), [ANTHROPIC_URL, DATABRICKS_URL])
        self.assertEqual(result["exit"], "budget-exhausted")
        third = self.entry(result, LINEAR)
        self.assertEqual((third["outcome"], third["status"], third["raw"]), ("not requested", None, None))
        self.assertIn("request limit", third["reason"])
        self.assertEqual(len(corpus.load(self.run_dir)[0]), 4)   # the two boards requested are saved

    def test_run_time_limit_stops_with_budget_exhausted(self):
        boards = [ANTHROPIC, DATABRICKS, LINEAR]
        with mock.patch.object(collect_module, "RUN_SECONDS", 2.0):
            result = self.collect({b.url: ok(b) for b in boards}, boards)
        self.assertEqual(self.transport.urls(), [ANTHROPIC_URL, DATABRICKS_URL])
        self.assertEqual(result["exit"], "budget-exhausted")
        self.assertEqual(self.entry(result, LINEAR)["outcome"], "not requested")

    def test_waits_between_requests(self):
        boards = [ANTHROPIC, DATABRICKS, LINEAR]
        self.collect({b.url: ok(b) for b in boards}, boards)
        self.assertEqual(self.time.log, [("get", ANTHROPIC_URL), ("sleep", 1.0), ("get", DATABRICKS_URL),
                                         ("sleep", 1.0), ("get", LINEAR_URL)])


class CommandLineTest(unittest.TestCase):
    """python3 -B -m fineprint collect, with the network replaced by fakes."""

    def setUp(self):
        self.project = Project()
        self.addCleanup(self.project.cleanup)
        self.root = self.project.root
        self.time = FakeTime()

    def run_main(self, *argv, get):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = main(list(argv), root=self.root, get=get, clock=self.time.clock, sleep=self.time.sleep,
                        wall=self.time.wall)
        return code, printed.getvalue()

    def test_the_command_needs_an_approval(self):
        def no_request(url, deadline):
            raise AssertionError(f"no request may be sent: {url}")

        code, printed = self.run_main("collect", "--run-id", "R1", get=no_request)
        self.assertEqual(code, 1)
        self.assertIn("(approval)", printed)
        code, printed = self.run_main("collect", "--run-id", "R1", "--approve", "R1:many", get=no_request)
        self.assertEqual(code, 2)
        self.assertFalse((self.root / "runs").exists())

    def test_the_command_collects_the_capture_boards(self):
        transport = FakeTransport(self.time.clock, {b.url: ok(b) for b in CAPTURE_BOARDS})
        code, printed = self.run_main("collect", "--run-id", "R1", "--approve", f"R1:{len(CAPTURE_BOARDS)}",
                                      get=transport)
        self.assertEqual(code, 0, printed)
        self.assertEqual(transport.urls(), [b.url for b in CAPTURE_BOARDS])
        self.assertIn("runs/R1/results.md", printed)
        items, boards = corpus.load(self.root / "runs" / "R1")
        self.assertEqual([b["board"] for b in boards], [b.name for b in CAPTURE_BOARDS])


if __name__ == "__main__":
    unittest.main()
