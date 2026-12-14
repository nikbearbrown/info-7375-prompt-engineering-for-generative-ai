"""S1-S7 end to end on SEEDED fixtures: approve/commit, two-run diff, stale proposal, partial runs, refusals."""
import json
import unittest

from agent4.approve import approve, commit
from agent4.config import ConfigError, check_allowed, list_url
from agent4.fetch import TransportFailure
from agent4.run import memory_store, run
from tests.helpers import board, cleanup, job, make_root, standard_jobs, transport

Q = dict(mode="seeded", sleep=lambda s: None)


class Flow(unittest.TestCase):
    def setUp(self):
        self.root = make_root()

    def tearDown(self):
        cleanup(self.root)

    def go(self, rid, k, h, **kw):
        return run(self.root, transport=transport(k, h, kw.pop("extra", None)), run_id=rid, **Q, **kw)

    def ok(self, rid):
        self.assertEqual(approve(self.root, rid, "Test Student", "fixture approval"), 0)
        return commit(self.root, rid, memory_store(self.root))

    def test_two_runs_diff_and_fresh_is_not_true(self):
        k, h = standard_jobs()
        self.assertEqual(self.go("d1-seeded", k, h), 0)
        self.assertEqual(self.ok("d1-seeded"), 0)
        k2 = [j for j in k if j["id"] != 100] + [job(200)]            # one gone, one new
        self.assertEqual(self.go("d2-seeded", k2, h), 0)
        diff = json.loads((self.root / "runs/d2-seeded/proposed-diff.json").read_text())["diff"]["greenhouse/klaviyo"]
        self.assertEqual((diff["new"], diff["not_observed"]), (["greenhouse/klaviyo/200"], ["greenhouse/klaviyo/100"]))
        chk = json.loads((self.root / "runs/d2-seeded/checks.json").read_text())
        self.assertEqual([(a["id"], a["http_status"], a["result"]) for a in chk["_absence"]],
                         [("100", 404, "contradicted")])                  # remembered as listed, source says gone
        self.assertEqual(self.ok("d2-seeded"), 0)
        mem, rev, _ = memory_store(self.root).read()
        self.assertEqual(rev, 2)
        gone = mem["postings"]["greenhouse/klaviyo/100"]
        self.assertEqual(gone["status"], "verified-not-listed")
        self.assertEqual(gone["first_observed"]["run_id"], "d1-seeded")      # provenance kept, not deleted
        self.assertEqual(gone["verified_absent_at"]["http_status"], 404)

    def test_second_proposal_from_same_revision_is_rejected(self):
        k, h = standard_jobs()
        self.go("a-seeded", k, h)
        self.go("b-seeded", k, h)                       # both proposals start from revision 0
        self.assertEqual(self.ok("a-seeded"), 0)
        before = (self.root / "state/memory.json").read_bytes()
        self.assertEqual(self.ok("b-seeded"), 5)
        self.assertEqual((self.root / "state/memory.json").read_bytes(), before)
        res = json.loads((self.root / "runs/b-seeded/commit-result.json").read_text())
        self.assertEqual((res["result"], res["current_revision"]), ("stale-write-rejected", 1))

    def test_commit_refused_without_approval_or_after_edit(self):
        k, h = standard_jobs()
        self.go("c-seeded", k, h)
        self.assertEqual(commit(self.root, "c-seeded", memory_store(self.root)), 2)   # no approval
        approve(self.root, "c-seeded", "Test Student", "fixture approval")
        p = self.root / "runs/c-seeded/report.md"
        p.write_text(p.read_text() + "\nedited after approval\n")
        self.assertEqual(commit(self.root, "c-seeded", memory_store(self.root)), 2)
        self.assertFalse((self.root / "state/memory.json").exists())

    def test_failed_board_is_partial_and_healthy_board_still_saves(self):
        # MY-DECISIONS A7 (Ashwin, 2026-12-06): the healthy board may update after approval; the failed board
        # keeps its previous records and its own last complete observation time; the run stays labeled partial.
        k, h = standard_jobs()
        self.go("e1-seeded", k, h, source_times={"klaviyo": "2026-11-09T20:21:52Z", "hubspotjobs": "2026-11-09T20:21:52Z"})
        self.ok("e1-seeded")
        fail = {list_url("hubspotjobs"): TransportFailure("timeout", "seeded timeout")}
        self.assertEqual(self.go("e2-seeded", k + [job(201)], h, extra=fail), 1)
        rd = self.root / "runs/e2-seeded"
        self.assertEqual(json.loads((rd / "status.json").read_text())["status"], "partial-awaiting-approval")
        report = (rd / "report.md").read_text()
        self.assertIn("**Partial run:** greenhouse/hubspotjobs not usable", report)
        self.assertIn("[seen-hubspotjobs] greenhouse/hubspotjobs: last complete observation 2026-11-09T20:21:52Z", report)
        before = json.loads((rd / "baseline-memory.json").read_text())
        self.assertEqual(self.ok("e2-seeded"), 0)
        mem, rev, _ = memory_store(self.root).read()
        hub = lambda d: ({k: v for k, v in d["postings"].items() if v["board"] == "hubspotjobs"},
                         d["boards"]["greenhouse/hubspotjobs"])
        self.assertEqual((rev, hub(mem)), (2, hub(before)))   # frozen: records and last_complete unchanged
        self.assertIn("greenhouse/klaviyo/201", mem["postings"])  # the healthy board moved forward
        self.assertEqual(mem["boards"]["greenhouse/klaviyo"]["last_complete"]["run_id"], "e2-seeded")
        attempts = [json.loads(l) for l in (rd / "trace.jsonl").read_text().splitlines()]
        hub_tries = [e for e in attempts if e.get("event") == "attempt" and "hubspotjobs/jobs?" in e.get("url", "")]
        self.assertEqual(len(hub_tries), 2)               # one retry, then stop

    def test_truncated_nonempty_list_is_frozen_not_removed(self):
        k = [job(1000 + i) for i in range(150)]
        _, h = standard_jobs()
        self.go("t1-seeded", k, h)
        self.ok("t1-seeded")
        self.assertEqual(self.go("t2-seeded", k[:3], h), 1)
        rd = self.root / "runs/t2-seeded"
        prop = json.loads((rd / "proposed-memory.json").read_text())
        base = json.loads((rd / "baseline-memory.json").read_text())
        kl = lambda d: {k: v for k, v in d["postings"].items() if v["board"] == "klaviyo"}
        self.assertEqual(kl(prop), kl(base))                 # 147 postings are not marked gone
        boards = json.loads((rd / "proposed-diff.json").read_text())
        self.assertFalse(boards["boards"]["greenhouse/klaviyo"]["usable"])
        self.assertIn("anomaly", boards["boards"]["greenhouse/klaviyo"]["why"][0])
        self.assertNotIn("greenhouse/klaviyo", boards["diff"])   # no removal claims at all

    def test_source_time_going_backwards_freezes_the_board(self):
        # R6 (MY-DECISIONS A5): replaying an older observation over newer memory must not reverse the diff.
        k, h = standard_jobs()
        later = "2026-12-06T15:00:00Z"
        self.go("r1-seeded", k, h, source_times={"klaviyo": later, "hubspotjobs": later})
        self.ok("r1-seeded")
        older = [j for j in k if j["id"] != 100]
        self.assertEqual(self.go("r2-seeded", older, h, source_times={"klaviyo": "2026-11-09T20:21:52Z",
                                                                      "hubspotjobs": later}), 1)
        d = json.loads((self.root / "runs/r2-seeded/proposed-diff.json").read_text())
        self.assertFalse(d["boards"]["greenhouse/klaviyo"]["usable"])
        self.assertIn("source time goes backwards", d["boards"]["greenhouse/klaviyo"]["why"][0])
        self.assertNotIn("greenhouse/klaviyo", d["diff"])         # 100 is not reported as removed
        self.assertTrue(d["boards"]["greenhouse/hubspotjobs"]["usable"])

    def test_source_times_refused_in_live_mode(self):
        k, h = standard_jobs()
        code = run(self.root, mode="live", transport=transport(k, h), run_id="st-live", sleep=lambda s: None,
                   source_times={"klaviyo": "2026-11-09T20:21:52Z"})
        self.assertEqual(code, 3)

    def test_meta_total_mismatch_is_incomplete(self):
        k, h = standard_jobs()
        t = transport(k, h)
        t.table[list_url("klaviyo")] = (200, board(k, total=len(k) + 5))
        self.assertEqual(run(self.root, transport=t, run_id="m-seeded", **Q), 1)

    def test_budget_never_exceeded_when_everything_fails(self):
        k, h = standard_jobs()
        t = transport(k, h)
        for u in list(t.table):
            t.table[u] = (503, b"busy")
        run(self.root, transport=t, run_id="b-seeded", **Q)
        self.assertLessEqual(len(t.calls), 12)
        self.assertEqual(len(t.calls), 4)                 # 2 boards x (1 try + 1 retry); nothing else to check

    def test_allow_list_and_config_refusals(self):
        with self.assertRaises(ConfigError):
            check_allowed("https://example.com/v1/boards/klaviyo/jobs?content=true", ("klaviyo",))
        with self.assertRaises(ConfigError):
            check_allowed("https://boards-api.greenhouse.io/v1/boards/other/jobs?content=true", ("klaviyo",))
        cfg = self.root / "config/boards.json"
        cfg.write_text(cfg.read_text().replace("hubspotjobs", "openai"))
        k, h = standard_jobs()
        self.assertEqual(self.go("x-seeded", k, h), 3)

    def test_filter_disagreement_is_run_fatal(self):
        f = self.root / "config/filter.json"
        f.write_text(f.read_text().replace('"threshold": 7', '"threshold": 6'))
        k, h = standard_jobs()
        self.assertEqual(self.go("f-seeded", k, h), 3)


if __name__ == "__main__":
    unittest.main()
