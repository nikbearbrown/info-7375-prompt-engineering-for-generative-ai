"""The SEEDED two-day replay's plumbing, on FIXTURE responses in a throwaway project (never the real files)."""
import json
import unittest
from unittest import mock

from agent4 import replay
from agent4.approve import approve, commit
from agent4.config import job_url
from agent4.run import memory_store
from tests.helpers import board, cleanup, job, make_root, standard_jobs

DEC6 = "runs/fixture-live"


class Replay(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        k, h = standard_jobs()
        for b, jobs in (("klaviyo", k), ("hubspotjobs", h)):
            p = self.root / f"fixture-nov9/{b}.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(board(jobs))
        k2 = [j for j in k if j["id"] not in (100, 101)]                 # two postings gone on day 2
        run = self.root / DEC6
        (run / "raw").mkdir(parents=True)
        (run / "raw/k.json").write_bytes(board(k2))
        (run / "raw/h.json").write_bytes(board(h))
        (run / "raw/gone100.json").write_bytes(b'{"status":404,"error":"Job not found"}')
        (run / "status.json").write_text(json.dumps({"boards": {
            "greenhouse/klaviyo": {"observed_utc": "2026-12-06T18:57:28Z", "source_raw": "raw/k.json"},
            "greenhouse/hubspotjobs": {"observed_utc": "2026-12-06T18:57:28Z", "source_raw": "raw/h.json"}}}))
        (run / "checks.json").write_text(json.dumps({"_liveness": [], "_absence": [
            {"url": job_url("klaviyo", "100"), "http_status": 404, "checked_utc": "2026-12-06T18:57:29Z",
             "raw": "raw/gone100.json", "outcome": "http"}]}))
        self.patch = mock.patch.multiple(replay, JS2_NOV9="fixture-nov9/{board}.json", DEC6_RUN=DEC6)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        cleanup(self.root)

    def test_two_days_diff_original_times_and_no_invented_responses(self):
        sroot = self.root / replay.SEEDED_ROOT
        self.assertEqual(replay.replay_day(self.root, 1, sleep=lambda s: None), 0)
        d1 = "day1-2026-11-09T20-21-52Z-seeded"
        r1 = (sroot / "runs" / d1 / "report.md").read_text()
        self.assertIn("SEEDED", r1)
        self.assertNotIn("HTTP None", r1)                                  # no saved per-job response on day 1
        self.assertIn("the individual recheck got no response (check: insufficient)", r1)
        approve(sroot, d1, "Test Student", "fixture approval")
        self.assertEqual(commit(sroot, d1, memory_store(sroot)), 0)
        self.assertEqual(replay.replay_day(self.root, 2, sleep=lambda s: None), 0)
        d2 = sroot / "runs/day2-2026-12-06T18-57-28Z-seeded"
        diff = json.loads((d2 / "proposed-diff.json").read_text())["diff"]["greenhouse/klaviyo"]
        self.assertEqual(diff["not_observed"], ["greenhouse/klaviyo/100", "greenhouse/klaviyo/101"])
        absence = {a["id"]: a for a in json.loads((d2 / "checks.json").read_text())["_absence"]}
        self.assertEqual((absence["100"]["result"], absence["100"]["checked_utc"]), ("contradicted", "2026-12-06T18:57:29Z"))
        self.assertIn("replayed_utc", absence["100"])                    # replay time kept separately
        self.assertEqual((absence["101"]["result"], absence["101"]["http_status"]), ("insufficient", None))  # not invented
        notes = json.loads((sroot / "shared/notes.json").read_text())
        self.assertEqual(notes["boards"]["greenhouse/klaviyo"]["observed_utc"], "2026-12-06T18:57:28Z")
        self.assertEqual(notes["namespace"], "seeded-nov9-dec6")
        self.assertFalse((self.root / "state").exists())                 # the live memory is never touched
        src = json.loads((d2 / "replay-sources.json").read_text())
        self.assertEqual(len(src["sources"]), 3)

    def test_a_day_cannot_run_twice(self):
        replay.replay_day(self.root, 1, sleep=lambda s: None)
        with self.assertRaises(SystemExit):
            replay.replay_day(self.root, 1, sleep=lambda s: None)
