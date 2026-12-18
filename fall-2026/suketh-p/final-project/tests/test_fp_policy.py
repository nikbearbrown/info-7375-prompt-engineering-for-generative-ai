"""The capture boards and the network policy (DESIGN.md 5.8; plan Task 3), written before
fineprint/boards.py and fineprint/policy.py existed.

Every approval here is a SIMULATED approval fixture, not a decision by a person. Nothing here
sends a request: the policy only answers whether one may be sent. The endpoints are the literal
ones in tests/fakes.py, written out by hand."""

import os
import tempfile
import unittest
from pathlib import Path

from fineprint.boards import CAPTURE_BOARDS, Board
from fineprint.policy import ALLOWED_HOSTS, NetworkApproval, NetworkPolicy
from jobwatch.errors import PolicyDenied
from tests.fakes import ANTHROPIC_URL, DATABRICKS_URL, LINEAR_URL

APPROVED = (ANTHROPIC_URL, DATABRICKS_URL, LINEAR_URL)
# Capture request C1's nine addresses, in its order (approvals/REQUEST-C1.md), approved by the
# student on 2026-12-13 (approvals/APPROVALS.md).
C1_URLS = (
    "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true",
    "https://boards-api.greenhouse.io/v1/boards/databricks/jobs?content=true",
    "https://api.ashbyhq.com/posting-api/job-board/linear",
    "https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true",
    "https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true",
    "https://boards-api.greenhouse.io/v1/boards/hubspotjobs/jobs?content=true",
    "https://boards-api.greenhouse.io/v1/boards/realtimeboardglobal/jobs?content=true",
    "https://api.ashbyhq.com/posting-api/job-board/openai",
    "https://api.ashbyhq.com/posting-api/job-board/notion",
)


class PolicyTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def policy(self, approval="R1:5", run_id="R1"):
        return NetworkPolicy(self.root, run_id, APPROVED, NetworkApproval.parse(approval) if approval else None)

    def assertRefused(self, rule, call, *args):
        with self.assertRaises(PolicyDenied) as caught:
            call(*args)
        self.assertEqual(caught.exception.rule, rule)


class RequestTest(PolicyTestCase):
    def test_no_approval_refuses_every_request(self):
        policy = self.policy(approval=None)
        for method, url in (("GET", ANTHROPIC_URL), ("GET", LINEAR_URL), ("POST", ANTHROPIC_URL),
                            ("GET", "http://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true"),
                            ("GET", "https://example.com/x")):
            with self.subTest(method=method, url=url):
                self.assertRefused("approval", policy.check_request, method, url)
        self.assertRefused("approval", policy.count_request)

    def test_approval_for_another_run_refused(self):
        policy = self.policy(approval="R2:5", run_id="R1")
        self.assertRefused("run", policy.check_request, "GET", ANTHROPIC_URL)
        self.assertRefused("run", policy.count_request)

    def test_post_refused(self):
        self.assertRefused("method", self.policy().check_request, "POST", ANTHROPIC_URL)

    def test_http_refused(self):
        self.assertRefused("scheme", self.policy().check_request, "GET",
                           "http://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true")

    def test_unlisted_host_refused(self):
        self.assertEqual(ALLOWED_HOSTS, frozenset({"boards-api.greenhouse.io", "api.ashbyhq.com"}))
        policy = self.policy()
        for url in ("https://example.com/x",
                    "https://boards-api.greenhouse.io.example.com/v1/boards/anthropic/jobs?content=true",
                    "https://someone@boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true",
                    "https://boards-api.greenhouse.io:8443/v1/boards/anthropic/jobs?content=true"):
            with self.subTest(url=url):
                self.assertRefused("host", policy.check_request, "GET", url)

    def test_listed_host_unlisted_path_refused(self):
        self.assertRefused("endpoint", self.policy().check_request, "GET",
                           "https://boards-api.greenhouse.io/v1/boards/other/jobs?content=true")

    def test_request_limit(self):
        policy = self.policy(approval="R1:2")
        for url in (ANTHROPIC_URL, LINEAR_URL):
            self.assertIsNone(policy.check_request("GET", url))
            policy.count_request()
        self.assertRefused("limit", policy.count_request)
        self.assertRefused("limit", policy.check_request, "GET", DATABRICKS_URL)
        self.assertEqual(policy.requests_used, 2)


class ApprovalTest(unittest.TestCase):
    def test_an_approval_names_one_run_and_a_request_limit(self):
        approval = NetworkApproval.parse("2026-12-13-capture-1:12")
        self.assertEqual((approval.run_id, approval.max_requests), ("2026-12-13-capture-1", 12))
        self.assertEqual(str(approval), "2026-12-13-capture-1:12")
        for text in ("R1", "R1:", ":3", "R1:0", "R1:-1", "R1:2.5", "R1:two", "R1:3:4", " R1:3", "../x:3"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    NetworkApproval.parse(text)


class WriteTest(PolicyTestCase):
    def test_write_inside_run_only(self):
        policy = self.policy()
        self.assertEqual(policy.check_write("runs/R1/raw/x.gz"), self.root / "runs" / "R1" / "raw" / "x.gz")
        for path, rule in (("runs/R2/x", "not-writable"), ("persona/alex_morgan.json", "not-writable"),
                           ("runs/R1/../R2/x", "parent-traversal")):
            with self.subTest(path=path):
                self.assertRefused(rule, policy.check_write, path)

    def test_a_symlink_or_a_path_outside_the_project_is_refused(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        elsewhere = Path(outside.name).resolve()
        (self.root / "runs").mkdir()
        os.symlink(elsewhere, self.root / "runs" / "R1")
        policy = self.policy()
        self.assertRefused("symlink", policy.check_write, "runs/R1/x")
        self.assertRefused("outside-project", policy.check_write, elsewhere / "x")


class BoardTest(unittest.TestCase):
    def test_board_urls(self):
        self.assertEqual(Board("greenhouse", "anthropic").url,
                         "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true")
        self.assertEqual(Board("ashby", "linear").url, "https://api.ashbyhq.com/posting-api/job-board/linear")
        self.assertEqual(Board("greenhouse", "anthropic").name, "greenhouse/anthropic")
        self.assertEqual([b.url for b in CAPTURE_BOARDS], list(C1_URLS))
        # "Acme" and "acme" would share one raw file on a case-insensitive disk (the review of 293bfeaa,
        # Minor 3), so a slug must be lowercase.
        for ats, slug in (("lever", "x"), ("greenhouse", "a/b"), ("greenhouse", "../x"), ("ashby", ""),
                          ("greenhouse", "Anthropic"), ("ashby", "Linear")):
            with self.subTest(ats=ats, slug=slug):
                with self.assertRaises(ValueError):
                    Board(ats, slug)


if __name__ == "__main__":
    unittest.main()
