"""Build 3: S3, the draft summary, S5 and S8 in the run (agent/summary.py, agent/run.py;
EVIDENCE_MATRIX.md v1.3; PLAN.md v2.1 §1 S3, S5, S8, §3, §4; CONTRACT.md v0.13-v0.16; GATE.md v0.6).

Offline, through LoopCase from test_loop.py: the tool layer's opener answers only what each test
scripts, lookups included, and any socket fails the test. Every body, id, seed, state and sealed
list is constructed.
"""

import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import support
from support import constructed_state
from test_loop import AS, GH, LoopCase, ashby_body, ashby_job, gh_body, gh_job, ok, status

from agent import DOCUMENTS, limits, lookup, run as run_module
from agent import run0
from agent.lookup import FAKE_ID, lookup_url
from agent.run import run
from agent.summary import s8_summary

HOOK = "second-write-before-s7"


def found(posting_id):
    return ok(json.dumps({"id": int(posting_id), "title": "Constructed"}).encode())


NOT_FOUND = status(404, b'{"status": 404, "error": "Job not found"}')


class SummaryCase(LoopCase):
    boards = [(GH, "stripe"), (AS, "notion")]

    def go(self, seeds=None, approvals=(), test_hook=None):
        return run(self.root / "config.json", seeds=seeds, approvals=approvals, clock=self.clock, now=self.now,
                   test_hook=test_hook)

    def look(self, posting_id, step):
        self.script.setdefault(lookup_url("stripe", posting_id), []).append(step)

    def controls(self, known="1"):
        self.look(FAKE_ID, NOT_FOUND)
        self.look(known, found(known))

    def lookups_sent(self):
        return [u for u in self.sent if "/jobs/" in u]

    def read(self, report, name):
        return json.loads((self.root / report["files"][name]).read_text(encoding="utf-8"))

    def results(self, report):
        return {r["claim_id"]: r for r in self.read(report, "checks")["results"]}

    def assert_facts_only_from_supported(self, report):
        """S8 states as fact only what S5 supported: every fact maps back to a supported result."""
        results = self.results(report)
        draft = self.read(report, "draft_summary")
        for posting in report["summary"]["postings"]:
            claims = {c["claim"]: c["id"] for p in draft["postings"] if (p["board"], p["id"]) == (posting["board"], posting["id"])
                      for c in p["claims"]}
            for fact in posting["facts"]:
                self.assertEqual(results[claims[fact]]["label"], "supported", fact)
        for board in report["summary"]["boards"]:
            for count in board["facts"]:
                self.assertEqual(results[f"{board['board']}#{count}"]["label"], "supported")


class LiveRun(SummaryCase):
    def setUp(self):
        super().setUp()
        self.write_state(1, {"greenhouse:stripe": ["1", "2"], "ashby:notion": ["n1"]})
        self.on(GH, "stripe", ok(gh_body(gh_job(1), gh_job(3), gh_job(4, title="Constructed Engineer"))))
        self.on(AS, "notion", ok(ashby_body(ashby_job("n1"), ashby_job("n2"))))

    def test_files_are_written_in_order_and_name_their_documents(self):
        """Before the JS5 gate build this pinned CONTRACT.md v0.18, GATE.md v0.6 and PLAN.md v2.2 (JS4's
        versions); the gate build brought them to CONTRACT.md v0.20, GATE.md v0.7 and PLAN.md v2.3. Before the
        evaluation harness's build (JS5 build 3) it pinned CONTRACT.md v0.20 and GATE.md v0.7; that build brings
        them to CONTRACT.md v0.22 and GATE.md v0.8. Before the claims checker's build (JS5 build 4) it pinned
        CONTRACT.md v0.22; that build brings it to v0.24, and GATE.md stays v0.8. Before build 5 (the expiry
        window's start) it pinned CONTRACT.md v0.24; that build brings it to v0.26, and GATE.md stays v0.8.
        PLAN.md stays v2.3 and EVIDENCE_MATRIX.md v1.3, as the code names them. The rest of the test is unchanged."""
        self.controls()
        for posting_id, step in (("3", found("3")), ("2", NOT_FOUND), ("4", found("4"))):
            self.look(posting_id, step)
        report = self.go()
        self.assertEqual(report["documents"], DOCUMENTS)
        self.assertEqual((report["contract_version"], report["gate_version"]), ("v0.26", "v0.8"))
        self.assertEqual(DOCUMENTS, {"GATE.md": "v0.8", "CONTRACT.md": "v0.26", "PLAN.md": "v2.3",
                                     "EVIDENCE_MATRIX.md": "v1.3"})
        for name in ("trace", "draft_summary", "checks"):
            data = self.read(report, name)
            self.assertTrue(report["files"][name].startswith("output/"))
            if name != "trace":
                self.assertEqual(data["documents"], DOCUMENTS)
        draft = self.read(report, "draft_summary")
        self.assertEqual(draft["written_before"], "S5")
        stripe = next(b for b in draft["boards"] if b["board"] == "greenhouse:stripe")
        self.assertEqual(stripe["counts"], {"fetched": 3, "new": 2, "still live": 1, "gone": 1})

    def test_lookups_run_controls_first_then_shortlisted_then_gone_then_other_new(self):
        self.controls()
        for posting_id, step in (("3", found("3")), ("2", NOT_FOUND), ("4", found("4"))):
            self.look(posting_id, step)
        report = self.go()
        self.assertEqual(self.lookups_sent(), [lookup_url("stripe", i) for i in (FAKE_ID, "1", "3", "2", "4")])
        self.assertEqual(report["budgets"]["lookups"], {"used": 5, "max": 12})
        results = self.results(report)
        self.assertEqual(results["greenhouse:stripe/3#5"]["label"], "supported")
        self.assertEqual(results["greenhouse:stripe/2#gone"]["label"], "supported")
        self.assertEqual(results["ashby:notion/n2#5"]["label"], "list-only")
        state = self.newest_state_data()["boards"]
        self.assertEqual((state["greenhouse:stripe"]["3"]["label"], state["greenhouse:stripe"]["2"]["flag"]),
                         ("supported", "gone"))
        self.assertIn("lookup", state["greenhouse:stripe"]["3"])
        stripe = next(p for p in report["summary"]["postings"] if p["id"] == "3")
        self.assertIn("Live on greenhouse:stripe's list.", stripe["facts"])
        self.assert_facts_only_from_supported(report)

    def test_a_disputed_lookup_holds_the_flag_and_is_reported_disputed(self):
        self.controls()
        for posting_id, step in (("3", NOT_FOUND), ("2", found("2")), ("4", found("4"))):
            self.look(posting_id, step)
        report = self.go()
        state = self.newest_state_data()["boards"]["greenhouse:stripe"]
        self.assertEqual((state["2"]["flag"], state["2"]["held_flag"], state["2"]["label"]), ("disputed", "live", "disputed"))
        self.assertEqual(state["3"]["flag"], "disputed")
        labeled = next(p for p in report["summary"]["postings"] if p["id"] == "3")["labeled"]
        self.assertIn("disputed", [entry["label"] for entry in labeled])
        stripe = next(b for b in report["summary"]["boards"] if b["board"] == "greenhouse:stripe")
        self.assertEqual(stripe["gone_labeled"][0]["label"], "disputed")
        self.assert_facts_only_from_supported(report)

    def test_shortlisted_lines_are_worded_as_the_matrix_says(self):
        self.controls()
        for posting_id, step in (("3", found("3")), ("2", NOT_FOUND), ("4", found("4"))):
            self.look(posting_id, step)
        report = self.go()
        draft = self.read(report, "draft_summary")
        three = next(p for p in draft["postings"] if p["id"] == "3")
        lines = [c["claim"] for c in three["claims"]]
        for line in ("The title names a target role: Product Manager.", "The title has no seniority word.",
                     "The text states no number of years.", "The text mentions Python.", "The text mentions SQL.",
                     "The location is workable: New York.", "Pay: not stated",
                     "Work authorization or sponsorship: not stated"):
            self.assertIn(line, lines)
        self.assertEqual(three["shortlist_position"], 2)  # F8: same score, ashby:notion's n2 ranks first
        four = next(p for p in draft["postings"] if p["id"] == "4")
        self.assertEqual([c["row"] for c in four["claims"]], ["New", "Title", "URL", "Location", "Still live"])
        results = self.results(report)
        self.assertEqual(results["greenhouse:stripe/3#2"]["label"], "supported")  # the title's field lookup
        self.assertEqual(results["greenhouse:stripe/3#2"]["check"], "field lookup: title")
        pay = next(r for r in results.values() if r["id"] == "3" and r["row"] == "Pay")
        self.assertEqual(pay["label"], "not stated")
        facts = next(p for p in report["summary"]["postings"] if p["id"] == "3")["facts"]
        self.assertNotIn("Pay: not stated", facts)  # "not stated" is a label, never a fact

    def test_the_gone_recount_reads_the_prior_live_flags(self):
        self.controls()
        for posting_id, step in (("3", found("3")), ("2", NOT_FOUND), ("4", found("4"))):
            self.look(posting_id, step)
        report = self.go()
        gone = self.results(report)["greenhouse:stripe#gone"]
        self.assertEqual((gone["label"], gone["extra"]["recounted"]), ("supported", 1))
        self.assertEqual(next(b for b in report["summary"]["boards"] if b["board"] == "greenhouse:stripe")["facts"]["gone"], 1)


class SeededAndEmpty(SummaryCase):
    def seed(self, name, body):
        (self.root / "evidence" / "seeded").mkdir(exist_ok=True)
        (self.root / "evidence" / "seeded" / name).write_bytes(body)
        return f"evidence/seeded/{name}"

    def seeds(self, stripe=None):
        return {"greenhouse:stripe": self.seed("stripe.json", stripe or gh_body(gh_job(1), gh_job(3))),
                "ashby:notion": self.seed("notion.json", ashby_body(ashby_job("n1"), ashby_job("n2")))}

    def test_a_seeded_run_makes_no_lookup_and_states_no_liveness_as_fact(self):
        self.write_state(1, {"greenhouse:stripe": ["1"], "ashby:notion": ["n1"]})
        report = self.go(seeds=self.seeds())
        self.assertEqual(self.sent, [])
        self.assertEqual(report["budgets"]["lookups"]["used"], 0)
        results = self.results(report)
        self.assertEqual(results["greenhouse:stripe/3#5"]["label"], "unchecked")
        self.assertIn("seeded run makes no lookup", results["greenhouse:stripe/3#5"]["detail"])
        self.assertEqual(results["ashby:notion/n2#5"]["label"], "list-only")
        for posting in report["summary"]["postings"]:
            self.assertFalse([f for f in posting["facts"] if f.startswith("Live on")])
        self.assert_facts_only_from_supported(report)

    def test_a_run_whose_shortlist_is_empty(self):
        self.write_state(1, {"greenhouse:stripe": [], "ashby:notion": []})
        stripe = gh_body(gh_job(7, title="Constructed Engineer"), gh_job(8, title="Senior Product Manager"))
        report = self.go(seeds={"greenhouse:stripe": self.seed("stripe.json", stripe),
                                "ashby:notion": self.seed("notion.json", ashby_body())})
        draft = self.read(report, "draft_summary")
        self.assertEqual(draft["shortlist"], [])
        self.assertEqual({p["id"] for p in draft["postings"]}, {"7", "8"})
        for posting in draft["postings"]:
            self.assertEqual([c["row"] for c in posting["claims"]], ["New", "Title", "URL", "Location", "Still live"])
        self.assertEqual(report["summary"]["withdrawn"], [])
        self.assertEqual(report["exit"]["kind"], "finished")
        self.assert_facts_only_from_supported(report)

    def test_a_report_never_states_an_unchecked_claim_as_fact(self):
        self.write_state(1, {"greenhouse:stripe": ["1"], "ashby:notion": ["n1"]})
        report = self.go(seeds=self.seeds())
        results = self.results(report)
        unchecked = {r["claim"] for r in results.values() if r["label"] != "supported"}
        self.assertTrue(unchecked)
        for posting in report["summary"]["postings"]:
            self.assertFalse(set(posting["facts"]) & unchecked)
            for entry in posting["labeled"]:
                self.assertIn(entry["label"], ("unchecked", "list-only", "I cannot tell", "disputed", "not stated"))
        self.assert_facts_only_from_supported(report)

    def test_a_stale_write_report_keeps_the_line_and_the_summary(self):
        self.write_state(1, {"greenhouse:stripe": ["1"], "ashby:notion": ["n1"]})
        report = self.go(seeds=self.seeds(), test_hook=HOOK)
        line = "stale write rejected: read version 1, file at version 2"
        written = json.loads((self.root / report["report_file"]).read_text(encoding="utf-8"))
        self.assertEqual(written["state"]["rejected"], line)
        self.assertEqual(written["exit"]["line"], f"incomplete — a required write was refused: {line}")
        self.assertEqual(written["test_hook"]["name"], HOOK)
        self.assertIsNotNone(written["summary"])
        self.assertEqual(self.state_files(), ["state_v1.json", "state_v2.json"])


class WithdrawnClaims(unittest.TestCase):
    def test_a_contradicted_claim_is_withdrawn_with_both_values(self):
        draft = {"boards": [{"board": "greenhouse:duolingo", "status": "ok",
                             "counts": {"fetched": 50, "new": 99, "still live": 8, "gone": 0}}],
                 "postings": []}
        results = [{"claim_id": f"greenhouse:duolingo#{c}", "claim": f"greenhouse:duolingo: {c} = {v}",
                    "label": "contradicted" if c == "new" else "supported", "check": "recount", "detail": "d",
                    "claimed": 99 if c == "new" else v, "found": 42 if c == "new" else v}
                   for c, v in draft["boards"][0]["counts"].items()]
        summary = s8_summary(draft, results, "d.json", "c.json")
        board = summary["boards"][0]
        self.assertNotIn("new", board["facts"])
        self.assertEqual((board["withdrawn"][0]["claimed"], board["withdrawn"][0]["found"]), (99, 42))
        self.assertEqual(summary["withdrawn"][0]["board"], "greenhouse:duolingo")


class OnePlaceForTheLimits(unittest.TestCase):
    def test_lookup_and_the_loop_take_the_limits_from_one_place(self):
        """CONTRACT v0.14 item 18: the 60-second and 12-lookup limits live in agent/limits.py."""
        self.assertEqual((run_module.MAX_SECONDS, lookup.RUN_SECONDS), (limits.MAX_SECONDS, limits.MAX_SECONDS))
        self.assertEqual((run_module.MAX_LOOKUPS, lookup.MAX_LOOKUPS), (limits.MAX_LOOKUPS, limits.MAX_LOOKUPS))
        self.assertEqual(lookup.LOOKUP_MIN_REMAINING, limits.LOOKUP_MIN_REMAINING)
        self.assertEqual((limits.MAX_SECONDS, limits.MAX_LOOKUPS, limits.LOOKUP_MIN_REMAINING), (60, 12, 10))
        for name in ("lookup.py", "run.py"):
            source = (support.JS1 / "agent" / name).read_text()
            self.assertNotIn("= 60", source)
            self.assertNotIn("= 12", source)


class RunAPrior(unittest.TestCase):
    """tools/build_run_a_prior.py's builder: Run 0, with the first 42 unsealed duolingo ids left out."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "vault").mkdir()
        sealed = [7000000, 7000003]  # constructed sealed ids among the first ones in body order
        (self.root / "vault" / "final_heldout_ids.tsv").write_text(
            "board_key\tid\tgroup\trank\n" + "".join(f"greenhouse:duolingo\t{i}\tproduct\tc\n" for i in sealed))
        config = {"boards": [{"ats": "greenhouse", "name": "duolingo"}], "allow_list": ["boards-api.greenhouse.io",
                  "api.ashbyhq.com"], "resume_path": "resume_persona.json", "state_dir": "state",
                  "evidence_dir": "evidence", "output_dir": "output"}
        (self.root / "config.json").write_text(json.dumps(config))
        self.folder = self.root / "evidence" / "seed_constructed"
        self.folder.mkdir(parents=True)

    def lay_out(self, count):
        self.ids = [7000000 + n for n in range(count)]
        body = gh_body(*(gh_job(i) for i in self.ids))
        name = "greenhouse_duolingo_2026-11-17T195340Z_a1.json"
        note = {"board": "greenhouse:duolingo", "fetched_at": "2026-11-17T19:53:40+00:00", "status": 200,
                "sha256": hashlib.sha256(body).hexdigest()}
        files = {name: body, name + ".sidecar.json": json.dumps(note).encode()}
        for n, data in files.items():
            (self.folder / n).write_bytes(data)
        (self.folder / "SUMS.txt").write_text("".join(f"{hashlib.sha256(d).hexdigest()}  {n}\n" for n, d in files.items()))

    def build(self):
        return run0.build(self.root, "evidence/seed_constructed", "SUMS.txt", leave_out=("greenhouse:duolingo", 42))

    def test_leaves_out_the_first_42_unsealed_ids_and_marks_the_state_constructed(self):
        self.lay_out(60)
        report = self.build()
        state = json.loads((self.root / "state" / "state_v1.json").read_text())
        unsealed = [str(i) for i in self.ids if i not in (7000000, 7000003)]
        self.assertEqual(state["constructed"]["left_out"], unsealed[:42])
        self.assertEqual(state["constructed"]["label"], "constructed")
        self.assertEqual(sorted(state["boards"]["greenhouse:duolingo"], key=int), unsealed[42:])
        self.assertTrue(state["run"].startswith("run_a_prior_report_"))
        self.assertEqual(report["constructed"]["left_out_count"], 42)
        # The planted run's S2 then finds exactly 42 new: the response holds every unsealed id.
        self.assertEqual(len(set(unsealed) - set(state["boards"]["greenhouse:duolingo"])), 42)

    def test_refuses_a_folder_that_already_holds_a_state(self):
        self.lay_out(60)
        (self.root / "state").mkdir()
        (self.root / "state" / "state_v1.json").write_text(json.dumps(constructed_state({})))
        with self.assertRaises(run0.Run0Error):
            self.build()

    def test_refuses_a_board_with_fewer_than_42_unsealed_ids(self):
        self.lay_out(43)  # 41 unsealed
        with self.assertRaises(run0.Run0Error):
            self.build()
        self.assertFalse((self.root / "state").exists() and list((self.root / "state").iterdir()))


if __name__ == "__main__":
    unittest.main()


class PlantedError(SummaryCase):
    """Seeded run (a) end to end (EVIDENCE_MATRIX.md v1.3 §4): the constructed prior state from
    tools/build_run_a_prior.py's builder, every board seeded, 99 planted against 42 in the trace."""

    boards = [(GH, "duolingo"), (AS, "notion")]
    SEALED = (7000000, 7000003)  # constructed sealed duolingo ids, early in the body's order

    def setUp(self):
        super().setUp()
        (self.root / "vault" / "final_heldout_ids.tsv").write_text(
            "board_key\tid\tgroup\trank\n" + "".join(f"greenhouse:duolingo\t{i}\tproduct\tc\n" for i in self.SEALED))
        self.folder = self.root / "evidence" / "seed_constructed"
        self.folder.mkdir(parents=True)
        self.ids = [7000000 + n for n in range(60)]
        files = {}
        for name, board, body in (
                ("greenhouse_duolingo_2026-11-17T195340Z_a1.json", "greenhouse:duolingo",
                 gh_body(*(gh_job(i, title="Constructed Engineer") for i in self.ids))),
                ("ashby_notion_2026-11-17T195340Z_a1.json", "ashby:notion", ashby_body(ashby_job("n1")))):
            note = {"board": board, "fetched_at": "2026-11-17T19:53:40+00:00", "status": 200,
                    "sha256": hashlib.sha256(body).hexdigest()}
            files[name], files[name + ".sidecar.json"] = body, json.dumps(note).encode()
        for n, data in files.items():
            (self.folder / n).write_bytes(data)
        (self.folder / "SUMS.txt").write_text("".join(f"{hashlib.sha256(d).hexdigest()}  {n}\n" for n, d in files.items()))
        run0.build(self.root, "evidence/seed_constructed", "SUMS.txt", leave_out=("greenhouse:duolingo", 42))
        self.seeds = {"greenhouse:duolingo": "evidence/seed_constructed/greenhouse_duolingo_2026-11-17T195340Z_a1.json",
                      "ashby:notion": "evidence/seed_constructed/ashby_notion_2026-11-17T195340Z_a1.json"}

    def plant(self, spec):
        return run(self.root / "config.json", seeds=self.seeds, clock=self.clock, now=self.now, plant_new_count=spec)

    def test_99_planted_42_in_the_trace_contradicted_withdrawn_and_nothing_written_to_the_state(self):
        control = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(control))
        __import__("shutil").copytree(self.root, control, dirs_exist_ok=True)

        report = self.plant(("greenhouse:duolingo", 99))
        self.assertEqual(self.sent, [])  # no board fetched live, no lookup
        trace = self.read(report, "trace")
        self.assertEqual(len(trace["boards"]["greenhouse:duolingo"]["new"]), 42)
        honest = self.read(report, "draft_summary")
        self.assertEqual(next(b for b in honest["boards"] if b["board"] == "greenhouse:duolingo")["counts"]["new"], 42)
        planted = self.read(report, "planted_draft")
        self.assertEqual(planted["planted"], {"constructed": True, "board": "greenhouse:duolingo", "count": "new",
                                              "planted": 99, "note": planted["planted"]["note"]})
        self.assertEqual(next(b for b in planted["boards"] if b["board"] == "greenhouse:duolingo")["counts"]["new"], 99)
        self.assertNotIn("was", json.dumps(planted["planted"]))
        self.assertEqual(self.read(report, "checks")["draft"], report["files"]["planted_draft"])  # S5 read the copy

        result = self.results(report)["greenhouse:duolingo#new"]
        self.assertEqual(result["label"], "contradicted")
        self.assertEqual((result["claimed"], result["found"], result["extra"]["in_trace"]), (99, 42, 42))
        self.assertIn("99 claimed, 42 recounted from the saved files, 42 in the trace", result["detail"])
        board = next(b for b in report["summary"]["boards"] if b["board"] == "greenhouse:duolingo")
        self.assertNotIn("new", board["facts"])
        self.assertEqual((board["withdrawn"][0]["claimed"], board["withdrawn"][0]["found"]), (99, 42))
        self.assertEqual(report["planted"], {"step": "plant-new-count", "board": "greenhouse:duolingo", "planted": 99,
                                             "honest_draft": report["files"]["draft_summary"], "applied": True,
                                             "file": report["files"]["planted_draft"]})
        self.assertEqual(report["summary"]["planted"], report["planted"])
        self.assert_facts_only_from_supported(report)

        # Nothing from the contradicted claim reaches the state: it equals an unplanted run's.
        unplanted = run(control / "config.json", seeds=self.seeds, clock=self.clock, now=self.now)
        self.assertIsNone(unplanted["planted"])
        mine = json.loads((self.root / report["state"]["written"]).read_text())
        theirs = json.loads((control / unplanted["state"]["written"]).read_text())
        self.assertEqual(mine["boards"], theirs["boards"])
        self.assertEqual(len(mine["boards"]["greenhouse:duolingo"]), 58)  # 60 ids, 2 sealed, none left out now
        self.assertNotIn("99", json.dumps(mine["boards"]))
        self.assertNotIn("planted", json.dumps(mine))

    def test_the_command_line_names_the_planted_step(self):
        from agent import __main__ as cli

        def go(config, **kwargs):
            return run(config, clock=self.clock, now=self.now, **kwargs)

        out = io.StringIO()
        with mock.patch.object(cli, "run", go), mock.patch("sys.stdout", out), mock.patch("sys.stderr", io.StringIO()):
            code = cli.main(["--config", str(self.root / "config.json"),
                             "--seed", f"greenhouse:duolingo={self.seeds['greenhouse:duolingo']}",
                             "--seed", f"ashby:notion={self.seeds['ashby:notion']}",
                             "--plant-new-count", "greenhouse:duolingo=99"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("planted step used: plant-new-count, greenhouse:duolingo new = 99 (constructed)", text)
        self.assertIn("WITHDRAWN greenhouse:duolingo: new = 99 (claimed 99, found 42)", text)

    def test_the_step_is_refused_before_any_fetch_or_write(self):
        for spec, why in ((("greenhouse:duolingo", 99), "seeded runs only"),
                          (("greenhouse:nosuchboard", 99), "not in the config"),
                          (("greenhouse:duolingo", -1), "whole number"),
                          (("greenhouse:duolingo", True), "whole number")):
            with self.subTest(spec=spec):
                before = self.tree()
                seeds = {} if why == "seeded runs only" else self.seeds
                report = run(self.root / "config.json", seeds=seeds, clock=self.clock, now=self.now, plant_new_count=spec)
                self.assertEqual(report["exit"]["kind"], "refused")
                self.assertIn(why, report["exit"]["line"])
                self.assertEqual(self.tree(), before)
                self.assertEqual(self.sent, [])

    def test_no_new_count_to_plant_into_is_reported_not_applied(self):
        (self.root / "evidence" / "seeded").mkdir()
        (self.root / "evidence" / "seeded" / "empty.json").write_bytes(gh_body())  # zero jobs, ids saved: failed
        seeds = dict(self.seeds, **{"greenhouse:duolingo": "evidence/seeded/empty.json"})
        report = run(self.root / "config.json", seeds=seeds, clock=self.clock, now=self.now,
                     plant_new_count=("greenhouse:duolingo", 99))
        self.assertFalse(report["planted"]["applied"])
        self.assertIn("no new count", report["planted"]["reason"])
        self.assertEqual(report["exit"]["line"], "finished — with failures: greenhouse:duolingo")
        self.assertNotIn("planted_draft", report["files"])
        self.assertEqual(self.read(report, "checks")["draft"], report["files"]["draft_summary"])
        from agent import __main__ as cli
        err = io.StringIO()
        with mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", err):
            cli.print_summary(report)
        self.assertIn("planted step not applied:", err.getvalue())


class DefaultLookupAnswers(SummaryCase):
    def test_only_the_lookup_form_gets_a_default_and_each_is_recorded(self):
        self.assertIsNone(self.default_lookup("https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true"))
        self.assertIsNone(self.default_lookup("https://api.ashbyhq.com/posting-api/job-board/notion/x"))
        self.write_state(1, {"greenhouse:stripe": ["1"], "ashby:notion": []})
        self.on(GH, "stripe", ok(gh_body(gh_job(1), gh_job(5))))
        self.on(AS, "notion", ok(ashby_body()))
        self.go()
        self.assertEqual(self.default_lookups, [(lookup_url("stripe", FAKE_ID), 404), (lookup_url("stripe", "1"), 200),
                                                (lookup_url("stripe", "5"), 200)])
