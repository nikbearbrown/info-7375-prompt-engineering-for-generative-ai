"""Tests of evaluation/failure_cases.py, the deliberate failure cases D1-D5 (EVALUATION-DESIGN.md section 4).

WRITTEN BY CLAUDE CODE on 2026-12-18, at Yash's request ("prepare the remaining deliberate failure tests D1-D5").
Not Yash's tests. The expected outcomes are his, in section 4; these tests check that the tool quotes them as
written, that a case that does not meet its expected outcome stays visible, and that the checks can fail: each
"would be caught" test plants a wrong behavior with mock and expects NOT MET. The real cases read JS2-JS5's committed
files (HISTORICAL, none in the pool) and are skipped when the sibling folders are absent. No network: every
transport is scripted and passes the real request policy first. Decisions exist only in temporary folders.
"""
import json
import pathlib
import re
import sys
import tempfile
import unittest
from unittest import mock

import gate_harness  # noqa: F401  (loads the network guard for this process)

PROJECT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "evaluation"))
import failure_cases as FC   # noqa: E402

SIBLINGS = FC.SIBLINGS
HAVE_SIBLINGS = all((SIBLINGS / d).is_dir() for d in ("js2-loop-tools-diff", "js3-filter-tool-score",
                                                      "js4-plan-evidence-memory", "js5-gate-register-run"))


def met(root, siblings):
    return {"checks": [FC.check("SYNTHETIC check", "fine", True)], "keys": []}


def files_in(folder):
    return {p: p.read_bytes() for p in sorted(pathlib.Path(folder).rglob("*")) if p.is_file()}


class Mechanics(unittest.TestCase):
    def test_a_failed_check_wins_over_a_judgment_and_a_judgment_is_never_met(self):
        ok, bad, judge = FC.check("a", "", True), FC.check("b", "", False), FC.check("c", "", None)
        self.assertEqual([FC.status_of(x) for x in ([ok], [ok, judge], [ok, judge, bad], [bad])],
                         ["met", "needs Yash's judgment", "NOT MET", "NOT MET"])

    def test_the_expected_outcomes_are_quoted_from_section_4_as_written(self):
        design = (PROJECT / "evaluation" / "EVALUATION-DESIGN.md").read_text(encoding="utf-8")
        expected = FC.design_expectations()
        self.assertEqual(sorted(expected), ["D1", "D2", "D3", "D4", "D5"])
        for cid, row in expected.items():
            with self.subTest(cid):
                line = f"| {cid} | {row['failure']} | {row['source']} | {row['expected']} |"
                self.assertIn("\n" + line + "\n", design)
        self.assertTrue(expected["D2"]["expected"].startswith("A confirmed 404 prevents adding the posting."))

    def test_a_design_without_every_case_is_refused(self):
        text = (PROJECT / "evaluation" / "EVALUATION-DESIGN.md").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "EVALUATION-DESIGN.md"
            f.write_text(re.sub(r"\n\| D5 \|[^\n]*", "", text), encoding="utf-8")
            with self.assertRaises(FC.InputError):
                FC.design_expectations(f)

    def test_a_case_that_is_not_met_or_cannot_run_stays_visible_and_fails_the_exit_code(self):
        def unmet(root, siblings):
            return {"checks": [FC.check("SYNTHETIC check", "it did the wrong thing", False)], "keys": []}

        def judged(root, siblings):
            return {"checks": [FC.check("SYNTHETIC judgment", "for Yash", None)], "keys": []}

        def broken(root, siblings):
            raise RuntimeError("SYNTHETIC crash")

        def missing(root, siblings):
            raise FC.NotRun("SYNTHETIC: the input is not on this machine")

        with tempfile.TemporaryDirectory() as d:
            doc = FC.run_all(PROJECT, pathlib.Path(d), {"D1": unmet, "D2": broken, "D3": missing, "D4": met,
                                                        "D5": judged})
        self.assertEqual(doc["summary"], {"D1": "NOT MET", "D2": "error", "D3": "not run", "D4": "met",
                                          "D5": "needs Yash's judgment"})
        text = FC.report(doc)
        for word in ("NOT MET", "ERROR", "SYNTHETIC crash", "NOT RUN", "[FAIL ]", "[JUDGE]"):
            self.assertIn(word, text)
        self.assertEqual(FC.exit_code(doc), 1)
        self.assertEqual(doc["cases"]["D1"]["expected"], FC.design_expectations()["D1"]["expected"])

    def test_the_exit_code_needs_every_case_met_or_judged_and_a_clean_pool_check(self):
        doc = {"summary": {"D1": "met", "D2": "needs Yash's judgment"},
               "pool_check": {"checked": True, "keys": 2, "in_pool": []}}
        self.assertEqual(FC.exit_code(doc), 0)
        self.assertEqual(FC.exit_code(dict(doc, pool_check={"checked": True, "keys": 2, "in_pool": ["anthropic:1"]})), 1)
        self.assertEqual(FC.exit_code(dict(doc, pool_check={"checked": False, "why": "x", "in_pool": []})), 1)

    def test_results_are_written_create_only(self):
        with tempfile.TemporaryDirectory() as d:
            doc = {"computed_at": "2026-12-18T15:00:00+00:00", "cases": {}}
            rel, _ = FC.write_results(doc, pathlib.Path(d))
            self.assertEqual(rel, "evaluation/results/failure-cases-20261218T150000Z.json")
            with self.assertRaises(FileExistsError):
                FC.write_results(doc, pathlib.Path(d))

    def test_d4_rule_keeps_only_postings_whose_one_exclusion_is_the_experience_rule(self):
        rows = [{"board": "OpenAI", "id": "b-2", "hard_exclusions": ["mandatory requirement of 5+ years is above the "
                                                                    "2-year cutoff"]},
                {"board": "OpenAI", "id": "a-1", "hard_exclusions": ["mandatory requirement of 5+ years is above the "
                                                                    "2-year cutoff", "no matching role"]},
                {"board": "Databricks", "id": "0", "hard_exclusions": ["mandatory requirement of 3 years is above the "
                                                                       "2-year cutoff"]},
                {"board": "Anthropic", "id": "c-3", "hard_exclusions": ["mandatory requirement of 3 years is above the "
                                                                       "2-year cutoff"]},
                {"board": "Anthropic", "id": "a-0", "hard_exclusions": ["no matching role"]}]
        pick, n = FC.d4_select(rows)
        self.assertEqual((pick["id"], n), ("b-2", 2))
        with self.assertRaises(FC.InputError):
            FC.d4_select(rows[4:])


class D1(unittest.TestCase):
    """D1 needs no sibling folder: its input is the SYNTHETIC fixture in evaluation/fixtures/."""

    def test_d1_is_met_offline_and_the_listing_url_is_restored(self):
        real = dict(FC.LIVE.LISTING_URLS)
        before = files_in(PROJECT / "simulated") if (PROJECT / "simulated").is_dir() else {}
        out = FC.run_case(FC.case_d1, PROJECT, SIBLINGS)
        self.assertEqual(out["status"], "met", FC.report({"cases": {"D1": dict(out, failure="D1", expected="")},
                                                           "pool_check": {"checked": False, "why": "-"}}))
        self.assertEqual(FC.LIVE.LISTING_URLS, real)
        self.assertEqual(files_in(PROJECT / "simulated") if (PROJECT / "simulated").is_dir() else {}, before)
        self.assertEqual(out["data_label"], "SYNTHETIC")

    def test_d1_restores_the_listing_url_even_when_the_run_raises(self):
        real = dict(FC.LIVE.LISTING_URLS)
        with mock.patch.object(FC.AGENT, "start_run", side_effect=RuntimeError("SYNTHETIC")):
            out = FC.run_case(FC.case_d1, PROJECT, SIBLINGS)
        self.assertEqual((out["status"], FC.LIVE.LISTING_URLS), ("error", real))

    def test_d1_would_catch_an_agent_that_retries_a_404(self):
        with mock.patch.object(FC.AGENT, "RETRY", FC.AGENT.RETRY | {404}):
            out = FC.run_case(FC.case_d1, PROJECT, SIBLINGS)
        self.assertEqual(out["status"], "NOT MET")
        self.assertEqual([c["passed"] for c in out["checks"]][-1], False)

    def test_the_d1_fixture_is_labeled_synthetic_and_its_board_name_is_made_up(self):
        fx = json.loads(FC.D1_FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual((fx["data_label"], fx["status"]), ("SYNTHETIC", 404))
        self.assertNotEqual(fx["url"], FC.LIVE.LISTING_URLS["anthropic"])
        self.assertIn(fx["board_name"], fx["url"])
        FC.policy.check_request("GET", fx["url"])            # the made-up board still passes the real policy


@unittest.skipUnless(HAVE_SIBLINGS, "the JS2-JS5 folders are not here (a sparse clone)")
class RealCases(unittest.TestCase):
    """D2-D5 on the committed HISTORICAL inputs. The statuses are the tool's results on 2026-12-18; D5 always waits
    for Yash, because one of its checks is his judgment."""

    def test_d2_to_d4_are_met_d5_waits_for_yash_and_no_posting_is_in_the_pool(self):
        doc = FC.run_all()
        self.assertEqual(doc["summary"], {"D1": "met", "D2": "met", "D3": "met", "D4": "met",
                                          "D5": "needs Yash's judgment"}, FC.report(doc))
        self.assertEqual(sum(1 for c in doc["cases"]["D5"]["checks"] if c["passed"] is None), 3)
        self.assertEqual((doc["pool_check"]["checked"], doc["pool_check"]["in_pool"]), (True, []))
        self.assertEqual(doc["pool_check"]["keys"], 26)
        self.assertEqual(FC.exit_code(doc), 0)

    def test_d2_would_catch_a_verification_that_does_not_remove_the_entry(self):
        with mock.patch.object(FC.GATE.Gate, "verify_entry",
                               lambda self, key: FC.GATE.Outcome("deferred", "liveness_unknown", "SYNTHETIC")):
            out = FC.run_case(FC.case_d2, FC.PROJECT, SIBLINGS)
        self.assertEqual(out["status"], "NOT MET")

    def test_d2_would_catch_a_verification_that_deletes_a_historical_record(self):
        real = FC.GATE.Gate.verify_entry

        def deleting(self, key):
            out = real(self, key)
            for p in sorted((self.store / "decisions").rglob("*.json")):
                p.unlink()
            return out
        with mock.patch.object(FC.GATE.Gate, "verify_entry", deleting):
            out = FC.run_case(FC.case_d2, FC.PROJECT, SIBLINGS)
        self.assertEqual(out["status"], "NOT MET")
        self.assertFalse(out["checks"][-1]["passed"])
        self.assertIn("decisions/", out["checks"][-1]["observed"])

    def test_d2_would_catch_a_gate_that_adds_a_posting_whose_lookup_answered_404(self):
        real = FC.LIVE.check

        def lenient(keys, transport, store, at, mode):
            results, f, s = real(keys, transport, store, at, mode)
            for r in results.values():
                if r["status"] == "removed":
                    r.update(status="inconclusive")
            return results, f, s
        with mock.patch.object(FC.LIVE, "check", lenient):
            out = FC.run_case(FC.case_d2, FC.PROJECT, SIBLINGS)
        self.assertEqual(out["status"], "NOT MET")

    def test_d3_would_catch_a_location_rule_that_no_longer_skips(self):
        real = FC.PROP.classify

        def no_location(job, board, *args, **kwargs):
            o = real(job, board, *args, **kwargs)
            if FC.LOCATION_REASON in (o.get("reason") or ""):
                o = dict(o, reason=o["reason"].replace(FC.LOCATION_REASON, "SYNTHETIC other reason"))
            return o
        with mock.patch.object(FC.PROP, "classify", no_location):
            out = FC.run_case(FC.case_d3, FC.PROJECT, SIBLINGS)
        self.assertEqual(out["status"], "NOT MET")

    def test_d4_would_catch_a_reason_that_does_not_record_the_required_years(self):
        real = FC.PROP.classify
        with mock.patch.object(FC.PROP, "classify",
                               lambda *a, **k: dict(real(*a, **k), reason="JS3 v1.2 rejected: SYNTHETIC")):
            out = FC.run_case(FC.case_d4, FC.PROJECT, SIBLINGS)
        self.assertEqual(out["status"], "NOT MET")


if __name__ == "__main__":
    unittest.main()
