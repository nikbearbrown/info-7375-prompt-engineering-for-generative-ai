"""Open status before a gate session (plan Task 12; JS5 APPROVAL.md's rule), written before
fineprint/liveness.py existed.

Every board response here is CONSTRUCTED (tests/fakes.py) and every approval is a SIMULATED fixture.
Nothing here sends a request."""

import gzip
import hashlib
import json
import unittest

from fineprint.liveness import check_open
from fineprint.policy import NetworkApproval
from jobwatch import net
from tests.fakes import (ASHBY_404_BODY, GH_404_BODY, Fail, FakeClock, FakeTransport, Project, ashby, ashby_job,
                         ashby_url_key, gh_job)
from tests.fakes import Reply as BoardReply

GH = "https://boards-api.greenhouse.io/v1/boards/simulated/jobs/{key}"
ASHBY_BOARD = "https://api.ashbyhq.com/posting-api/job-board/simulated"
UUID_A, UUID_B, UUID_C = ("6f1e2d3c-4b5a-4c6d-8e7f-0a1b2c3d4e5f", "0b9a8c7d-6e5f-4a3b-9c2d-1e0f9a8b7c6d",
                          "11111111-2222-4333-8444-555555555555")
WALL = "2026-12-15T12:30:00Z"


def gh(key):
    return {"label_id": f"L{key}", "board": "greenhouse/simulated", "key": str(key)}


def ab(uuid):
    return {"label_id": f"A-{uuid[:4]}", "board": "ashby/simulated", "key": ashby_url_key(uuid, "simulated")}


def job_body(job_id):
    return json.dumps(gh_job(job_id, "SIMULATED Engineer", "Boston, MA", "<p>SIMULATED.</p>")).encode("utf-8")


class LivenessTestCase(unittest.TestCase):
    def setUp(self):
        self.project = Project()
        self.addCleanup(self.project.cleanup)
        self.root = self.project.root
        self.clock = FakeClock()
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.clock.advance(seconds)

    def check(self, postings, script, approval="O1:10", run_id="O1"):
        self.get = FakeTransport(self.clock, script)
        return check_open(postings, run_id, self.root, NetworkApproval.parse(approval) if approval else None,
                          get=self.get, clock=self.clock, sleep=self.sleep, wall=lambda: WALL)

    def by_key(self, result):
        return {entry["key"]: entry for entry in result["postings"]}


class GreenhouseTest(LivenessTestCase):
    def test_greenhouse_200_naming_the_id_is_open(self):
        result = self.check([gh(101)], {GH.format(key=101): BoardReply(body=job_body(101))})
        entry = result["postings"][0]
        self.assertEqual((entry["state"], entry["source"], entry["http"], entry["checked_at"]),
                         ("open", "own-address", 200, WALL))
        self.assertEqual(entry["evidence"]["sha256"], hashlib.sha256(job_body(101)).hexdigest())
        self.assertTrue(entry["evidence"]["path"].startswith("runs/O1/raw/"))
        self.assertEqual(result["exit"], "finished")

    def test_404_is_gone(self):
        result = self.check([gh(101)], {GH.format(key=101): BoardReply(status=404, body=GH_404_BODY)})
        self.assertEqual(result["postings"][0]["state"], "gone")

    def test_wrong_id_timeout_redirect_or_bad_body_is_unverified(self):
        script = {GH.format(key=101): BoardReply(body=job_body(999)),
                  GH.format(key=102): Fail(net.Timeout, message="no answer (simulated)"),
                  GH.format(key=103): BoardReply(status=301, location="https://example.com/elsewhere"),
                  GH.format(key=104): BoardReply(body=b"<html>not a job</html>", content_type="text/html"),
                  GH.format(key=105): BoardReply(status=403, body=b"Forbidden"),
                  GH.format(key=106): Fail(net.ConnectionFailed)}
        result = self.check([gh(n) for n in range(101, 107)], script)
        states = {key: entry["state"] for key, entry in self.by_key(result).items()}
        self.assertEqual(states, {str(n): "unverified" for n in range(101, 107)})
        reasons = {key: entry["reason"] for key, entry in self.by_key(result).items()}
        self.assertIn("999", reasons["101"])
        self.assertIn("timeout", reasons["102"])
        self.assertIn("redirect", reasons["103"])
        self.assertIn("HTTP 403", reasons["105"])
        self.assertEqual(result["exit"], "finished")


class AshbyTest(LivenessTestCase):
    def test_ashby_listed_in_same_day_listing(self):
        listing = ashby(ashby_job(UUID_A, board="simulated"), ashby_job(UUID_B, board="simulated"))
        result = self.check([ab(UUID_A), gh(101), ab(UUID_B), ab(UUID_C)],
                            {ASHBY_BOARD: BoardReply(body=listing), GH.format(key=101): BoardReply(body=job_body(101))})
        self.assertEqual(self.get.urls(), [ASHBY_BOARD, GH.format(key=101)])      # one request for the board
        entries = self.by_key(result)
        first, second, missing = (entries[ashby_url_key(u, "simulated")] for u in (UUID_A, UUID_B, UUID_C))
        self.assertEqual((first["state"], first["source"]), ("open", "board-listing"))
        self.assertEqual(second["state"], "open")
        self.assertIn(f"listed as of {WALL}", first["reason"])
        self.assertEqual(first["evidence"], second["evidence"])
        self.assertEqual(missing["state"], "unverified")
        self.assertIn("not in", missing["reason"])

    def test_ashby_listing_that_fails_leaves_its_postings_unverified(self):
        result = self.check([ab(UUID_A)], {ASHBY_BOARD: BoardReply(status=404, body=ASHBY_404_BODY)})
        self.assertEqual(result["postings"][0]["state"], "unverified")


class PolicyTest(LivenessTestCase):
    def test_no_approval_no_request(self):
        for approval in (None, "O2:5"):
            with self.subTest(approval=approval):
                result = self.check([gh(101)], {}, approval=approval)
                self.assertEqual(result["exit"], "error")
                self.assertEqual(self.get.calls, [])
                self.assertFalse((self.root / "runs" / "O1").exists())

    def test_existing_run_folder_refused(self):
        (self.root / "runs" / "O1").mkdir(parents=True)
        result = self.check([gh(101)], {})
        self.assertEqual(result["exit"], "error")
        self.assertIn("already exists", result["reason"])
        self.assertEqual(self.get.calls, [])

    def test_request_limit(self):
        script = {GH.format(key=n): BoardReply(body=job_body(n)) for n in (101, 102, 103)}
        result = self.check([gh(101), gh(102), gh(103)], script, approval="O1:2")
        self.assertEqual(result["exit"], "budget-exhausted")
        self.assertEqual(len(self.get.calls), 2)
        third = self.by_key(result)["103"]
        self.assertEqual(third["state"], "unverified")
        self.assertIn("not requested", third["reason"])

    def test_raw_saved_and_hashed_before_reading(self):
        bad = b"{not json"
        result = self.check([gh(101), gh(102)], {GH.format(key=101): BoardReply(body=job_body(101)),
                                                 GH.format(key=102): BoardReply(body=bad)})
        for key, body in (("101", job_body(101)), ("102", bad)):
            entry = self.by_key(result)[key]
            saved = self.root / entry["evidence"]["path"]
            self.assertEqual(gzip.decompress(saved.read_bytes()), body)
            self.assertEqual(entry["evidence"]["sha256"], hashlib.sha256(body).hexdigest())
        self.assertEqual(self.by_key(result)["102"]["state"], "unverified")

    def test_one_second_between_requests_and_the_file_written(self):
        script = {GH.format(key=n): BoardReply(body=job_body(n)) for n in (101, 102)}
        result = self.check([gh(101), gh(102)], script)
        self.assertEqual(self.sleeps, [1.0])
        saved = json.loads((self.root / "runs" / "O1" / "open-status.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, result)
        self.assertEqual([e["label_id"] for e in saved["postings"]], ["L101", "L102"])
        written = sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file())
        self.assertEqual([p for p in written if not p.startswith("runs/O1/") and not p.startswith("persona/")], [])


if __name__ == "__main__":
    unittest.main()
