"""S2 and S7 wired into the run (agent/run.py; CONTRACT.md v0.13 items 3-5, v0.14; PLAN.md v2.1 §0, §4;
PREMORTEM.md §3's test hook).

Offline, through LoopCase from test_loop.py: the tool layer's opener is a script keyed by URL
and any socket fails the test. Every board body, id, seed and sealed list is constructed.
"""

import hashlib
import json

from support import constructed_state
from test_loop import AS, GH, LoopCase, NOT_FOUND_ASHBY, ashby_body, ashby_job, gh_body, gh_job, ok

from agent.fetch import utc_stamp
from agent.run import run
from test_loop import BASE

HOOK = "second-write-before-s7"


class ThreeDaysThroughTheRun(LoopCase):
    """PLAN.md v2.1 §6's pin, through run(): X on day 1, gone on day 2, still seen on day 3."""

    boards = [(GH, "duolingo")]

    def test_gone_then_still_seen_never_new_twice(self):
        self.on(GH, "duolingo", ok(gh_body(gh_job(1), gh_job(2), gh_job(3))))
        self.go()  # baseline, version 1
        self.on(GH, "duolingo", ok(gh_body(gh_job(1), gh_job(2), gh_job(3), gh_job(555))))
        day1 = self.line(self.go(), "greenhouse:duolingo")
        self.on(GH, "duolingo", ok(gh_body(gh_job(1), gh_job(2), gh_job(3))))
        day2 = self.line(self.go(), "greenhouse:duolingo")
        self.on(GH, "duolingo", ok(gh_body(gh_job(1), gh_job(2), gh_job(3), gh_job(555))))
        day3 = self.line(self.go(), "greenhouse:duolingo")
        self.assertEqual((day1["new_ids"], day2["new_ids"], day3["new_ids"]), (["555"], [], []))
        self.assertEqual(day2["gone_ids"], ["555"])
        self.assertEqual((day3["already_seen"], day3["line"]), (4, "ok — 4 jobs, 0 new"))
        data = self.newest_state_data()
        self.assertEqual((data["version"], data["boards"]["greenhouse:duolingo"]["555"]["flag"]), (4, "live"))


class MemoryRulesThroughTheRun(LoopCase):
    boards = [(GH, "stripe"), (AS, "notion")]

    def test_a_sealed_id_never_reaches_a_line_a_record_a_count_or_the_state(self):
        self.write_state(1, {"greenhouse:stripe": [], "ashby:notion": []})
        self.on(GH, "stripe", ok(gh_body(gh_job(1), gh_job(999000999))))  # 999000999 is support's sealed id
        self.on(AS, "notion", ok(ashby_body(ashby_job("n1"))))
        report = self.go()
        line = self.line(report, "greenhouse:stripe")
        self.assertEqual((line["new_ids"], line["jobs_fetched"], line["line"]), (["1"], 1, "ok — 1 jobs, 1 new"))
        self.assertNotIn("999000999", json.dumps(report))
        self.assertNotIn("999000999", json.dumps(self.newest_state_data()))

    def test_isListed_false_is_not_new_not_counted_and_not_saved(self):
        self.write_state(1, {"greenhouse:stripe": [], "ashby:notion": []})
        self.on(GH, "stripe", ok(gh_body(gh_job(1))))
        self.on(AS, "notion", ok(ashby_body(ashby_job("n1", isListed=True), ashby_job("n2", isListed=False))))
        line = self.line(self.go(), "ashby:notion")
        self.assertEqual((line["new_ids"], line["jobs_fetched"]), (["n1"], 1))
        self.assertEqual(self.newest_state()["ashby:notion"], ["n1"])

    def test_partial_drop_is_failed_held_and_named_in_the_exit(self):
        self.write_state(1, {"greenhouse:stripe": [str(i) for i in range(1, 11)], "ashby:notion": []})
        before = self.newest_state_data()["boards"]["greenhouse:stripe"]
        self.on(GH, "stripe", ok(gh_body(gh_job(1), gh_job(2), gh_job(99))))
        self.on(AS, "notion", ok(ashby_body(ashby_job("n1"))))
        report = self.go()
        line = self.line(report, "greenhouse:stripe")
        self.assertEqual(line["line"], "failed — suspected partial drop: 3 jobs returned, 10 ids live before")
        self.assertNotIn("new_ids", line)
        self.assertEqual(report["exit"]["line"], "finished — with failures: greenhouse:stripe")
        self.assertEqual(self.newest_state_data()["boards"]["greenhouse:stripe"], before)
        self.assertEqual(len(list((self.root / "evidence").glob("greenhouse_stripe_*_a1.json"))), 1)  # still evidence

    def test_flags_carry_the_saved_response_as_source_and_its_fetch_time(self):
        self.on(GH, "stripe", ok(gh_body(gh_job(1))))
        self.on(AS, "notion", ok(ashby_body(ashby_job("n1"))))
        report = self.go()
        entry = self.newest_state_data()["boards"]["greenhouse:stripe"]["1"]
        saved = report["trace"][0]["saved"]
        body = (self.root / "evidence" / saved).read_bytes()
        self.assertEqual(entry["source"], {"file": saved, "sha256": hashlib.sha256(body).hexdigest()})
        sidecar = json.loads((self.root / "evidence" / report["trace"][0]["sidecar"]).read_text())
        self.assertEqual(entry["observed_at"], sidecar["fetched_at"])
        self.assertEqual((entry["label"], self.newest_state_data()["boards"]["ashby:notion"]["n1"]["label"]),
                         ("unchecked", "list-only"))


class SeededRuns(LoopCase):
    boards = [(GH, "stripe"), (AS, "notion")]

    def go(self, seeds=None, approvals=(), test_hook=None):
        return run(self.root / "config.json", seeds=seeds, approvals=approvals, clock=self.clock, now=self.now,
                   test_hook=test_hook)

    def seed(self, name, body, sidecar_at=None):
        (self.root / "evidence" / "seeded").mkdir(exist_ok=True)
        (self.root / "evidence" / "seeded" / name).write_bytes(body)
        if sidecar_at:
            note = {"fetched_at": sidecar_at, "sha256": hashlib.sha256(body).hexdigest()}
            (self.root / "evidence" / "seeded" / f"{name}.sidecar.json").write_text(json.dumps(note))
        return f"evidence/seeded/{name}"

    def seeds(self):
        return {"greenhouse:stripe": self.seed("stripe.json", gh_body(gh_job(1), gh_job(2)), "2026-11-17T19:53:39+00:00"),
                "ashby:notion": self.seed("notion.json", ashby_body(ashby_job("n1")))}

    def test_a_seed_takes_its_sidecar_time_or_the_run_start_labeled_so(self):
        report = self.go(seeds=self.seeds())
        self.assertEqual(self.sent, [])
        data = self.newest_state_data()["boards"]
        self.assertEqual(data["greenhouse:stripe"]["1"]["observed_at"], "2026-11-17T19:53:39+00:00")
        self.assertEqual(data["ashby:notion"]["n1"]["observed_at"], BASE.isoformat(timespec="seconds"))
        self.assertEqual(self.line(report, "ashby:notion")["source"]["at_from"],
                         "run start (the seed has no matching sidecar)")

    def test_the_hook_is_refused_unless_every_board_is_seeded(self):
        self.write_state(1, {"greenhouse:stripe": ["1"]})
        seeds = {"greenhouse:stripe": self.seeds()["greenhouse:stripe"]}
        before = self.tree()
        report = self.go(seeds=seeds, test_hook=HOOK)
        self.assertEqual(report["exit"]["kind"], "refused")
        self.assertIn("ashby:notion", report["exit"]["line"])
        self.assertEqual(self.sent, [])
        self.assertEqual(self.tree(), before)  # nothing fetched, nothing written

    def test_an_unknown_hook_is_refused(self):
        seeds = self.seeds()
        before = self.tree()
        report = self.go(seeds=seeds, test_hook="another-hook")
        self.assertEqual(report["exit"]["kind"], "refused")
        self.assertEqual(self.tree(), before)

    def test_no_hook_means_no_hook_in_the_report(self):
        report = self.go(seeds=self.seeds())
        self.assertIsNone(report["test_hook"])
        self.assertEqual(report["state"]["written"], "state/state_v1.json")

    def test_the_hook_writes_first_and_s7_is_rejected_as_stale(self):
        """PREMORTEM.md §3 steps 5-6, and PLAN.md v2.1 §4's stale-write row."""
        self.write_state(1, {"greenhouse:stripe": ["1"], "ashby:notion": []})
        v1 = (self.root / "state" / "state_v1.json").read_bytes()
        report = self.go(seeds=self.seeds(), test_hook=HOOK)
        self.assertEqual(report["test_hook"], {"name": HOOK, "used": True, "wrote": "state/state_v2.json"})
        line = "stale write rejected: read version 1, file at version 2"
        self.assertEqual(report["state"]["rejected"], line)
        self.assertIsNone(report["state"]["written"])
        self.assertEqual(report["exit"]["kind"], "incomplete")
        self.assertEqual(report["exit"]["line"], f"incomplete — a required write was refused: {line}")
        self.assertEqual(self.state_files(), ["state_v1.json", "state_v2.json"])  # nothing overwritten, no v3
        hook = self.newest_state_data()
        self.assertEqual((hook["run"], hook["built_from"]), ("test hook: second-write-before-s7 (seeded run)", 1))
        self.assertEqual(hook["boards"], json.loads(v1)["boards"])  # none of this run's flags landed
        self.assertNotIn("2", hook["boards"]["greenhouse:stripe"])
        self.assertEqual((self.root / "state" / "state_v1.json").read_bytes(), v1)
        lists = json.loads((self.root / report["state"]["rejected_lists"]).read_text())
        self.assertEqual(lists["boards"]["greenhouse:stripe"]["new"], ["2"])  # the write can be redone from these
        written = json.loads((self.root / report["report_file"]).read_text())
        self.assertEqual((written["test_hook"]["name"], written["state"]["rejected"]), (HOOK, line))

    def test_the_hook_on_an_empty_state_folder(self):
        report = self.go(seeds=self.seeds(), test_hook=HOOK)
        self.assertEqual(report["state"]["rejected"], "stale write rejected: read version 0, file at version 1")
        self.assertEqual(self.newest_state_data()["boards"], {})


class ExitCodeAndNames(LoopCase):
    boards = [(GH, "stripe")]

    def test_the_state_run_name_finds_its_report(self):
        self.on(GH, "stripe", ok(gh_body(gh_job(1))))
        report = self.go()
        data = self.newest_state_data()
        self.assertEqual(data["run"], f"run_report_{utc_stamp(BASE)}")
        self.assertTrue((self.root / data["report_file"]).is_file())
        self.assertEqual(data["report_file"], report["report_file"])
