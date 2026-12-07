"""S4 checks and the S6 post-render audit, including the planted errors (R1 counterexample)."""
import ast
import json
import unittest

from agent4 import compare
from agent4.audit import run_audit
from agent4.checks import check_claim
from agent4.run import run
from tests.helpers import HERE, cleanup, make_root, standard_jobs, transport


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = make_root()
        k, h = standard_jobs()
        assert run(cls.root, mode="seeded", transport=transport(k, h), run_id="p-seeded", sleep=lambda s: None) == 0
        cls.rd = cls.root / "runs/p-seeded"
        cls.text = (cls.rd / "report-candidate.md").read_text()
        cls.prop = json.loads((cls.rd / "proposed-memory-candidate.json").read_text())

    @classmethod
    def tearDownClass(cls):
        cleanup(cls.root)

    def audit(self, text):
        return run_audit(self.rd, text, self.prop)

    def test_planted_demo_plumbing_on_fixture_run(self):
        from unittest import mock
        from agent4 import planted
        cases = [("count", "greenhouse/klaviyo: 11 observed", "greenhouse/klaviyo: 99 observed"),
                 ("pay", "$150,000", "$160,000")]
        out = self.root / "evidence/planted-p-seeded"
        before = (self.rd / "report.md").read_bytes()
        with mock.patch.object(planted, "REPORT_CASES", cases):
            self.assertEqual(planted.planted_demo(self.root, "p-seeded", out), 0)
            self.assertEqual(planted.planted_demo(self.root, "p-seeded", out), 2)   # never overwrites
        res = json.loads((out / "planted-results.json").read_text())
        self.assertTrue(res["control"]["passed"])
        self.assertEqual([c["caught"] for c in res["cases"]], [True, True, True])
        self.assertEqual(res["cases"][-1]["result"], "contradicted")
        self.assertEqual((self.rd / "report.md").read_bytes(), before)              # run folder untouched

    def test_planted_demo_uses_the_runs_historical_memory_and_needs_a_new_failure(self):
        import shutil
        from unittest import mock
        from agent4 import planted
        root = make_root()
        try:
            hist = root / "historical/js1-klaviyo-2026-10-31"
            hist.mkdir(parents=True)
            shutil.copy(HERE / "historical/js1-klaviyo-2026-10-31/memory.json", hist / "memory.json")
            k, h = standard_jobs()
            self.assertEqual(run(root, mode="seeded", transport=transport(k, h), run_id="h-seeded",
                                 sleep=lambda s: None), 0)
            text = (root / "runs/h-seeded/report.md").read_text()
            self.assertIn("[hist-summary]", text)
            cases = [("count", "greenhouse/klaviyo: 11 observed", "greenhouse/klaviyo: 99 observed"),
                     ("harmless", "# Run report: Job-Search Agent", "# Run report: Job-Search Agent (copy)")]
            with mock.patch.object(planted, "REPORT_CASES", cases):
                code = planted.planted_demo(root, "h-seeded", root / "evidence/x")
            res = json.loads((root / "evidence/x/planted-results.json").read_text())
            self.assertTrue(res["control"]["passed"])                         # attempt-1 bug: this was False
            self.assertEqual([c["caught"] for c in res["cases"]], [True, False, True])
            self.assertEqual(code, 1)                                         # an uncaught case is not hidden
        finally:
            cleanup(root)

    def test_real_render_passes(self):
        self.assertTrue(self.audit(self.text)["passed"])
        self.assertIn("$120,000–$150,000 USD, per year", self.text)

    def test_planted_pay_160000_is_caught(self):
        bad = self.text.replace("$150,000", "$160,000")
        self.assertNotEqual(bad, self.text)
        f = self.audit(bad)["failures"]
        self.assertEqual([x["shown"] for x in f if "pay amount" in x["why"]], [[160000]])

    def test_planted_count_99_vs_trace_is_caught(self):
        bad = self.text.replace("greenhouse/klaviyo: 11 observed", "greenhouse/klaviyo: 99 observed")
        self.assertNotEqual(bad, self.text)
        f = self.audit(bad)["failures"]
        self.assertTrue(any(x.get("shown", [None])[0] == 99 and x["recomputed"][0] == 11 for x in f))

    def test_changed_observation_time_is_caught(self):
        import re
        bad = re.sub(r"(\[seen-klaviyo\][^\n]*?)(\d{4})-", lambda m: m.group(1) + "1999-", self.text, count=1)
        self.assertNotEqual(bad, self.text)
        self.assertTrue(any("observation time" in x["why"] for x in self.audit(bad)["failures"]))

    def test_unexplained_number_and_dropped_claim_are_caught(self):
        bad = self.text.replace("## Boards", "## Boards\n\nWe found 42 great jobs.")
        self.assertTrue(any("outside a tagged" in x["why"] for x in self.audit(bad)["failures"]))
        lines = [l for l in self.text.split("\n") if "-sponsorship]" not in l]
        self.assertTrue(any("displayed 0 times" in x["why"] for x in self.audit("\n".join(lines))["failures"]))

    def test_upgraded_qualifier_is_caught(self):
        bad = self.text.replace("none found (check: insufficient)", "none found (check: supported)")
        self.assertNotEqual(bad, self.text)
        self.assertTrue(any("qualifier" in x["why"] for x in self.audit(bad)["failures"]))

    def test_invented_unit_is_caught(self):
        bad = self.text.replace("per year", "per hour")
        self.assertTrue(any("per hour" in x["why"] for x in self.audit(bad)["failures"]))

    def test_mutated_producer_location_is_contradicted(self):
        claims = json.loads((self.rd / "claims.json").read_text())
        base = json.loads((self.rd / "baseline-memory.json").read_text())
        loc = next(c for c in claims if c["kind"] == "location")
        self.assertEqual(check_claim(loc, self.rd, base)["result"], "supported")
        loc["value"]["location_name"] = "Remote - USA"
        self.assertEqual(check_claim(loc, self.rd, base)["result"], "contradicted")
        new = next(c for c in claims if c["kind"] == "new")
        base["postings"][new["posting_key"]] = {"board": "klaviyo", "status": "listed"}
        self.assertEqual(check_claim(new, self.rd, base)["result"], "contradicted")


class Producer(unittest.TestCase):
    def test_revenue_is_not_pay_and_unit_needs_words(self):
        self.assertEqual(compare.pay_ranges("We have more than $1.5 billion in annual revenue."), [])
        r = compare.pay_ranges("Base Pay Range For US Locations: $116,000 &mdash; $174,000 USD")
        self.assertEqual(r, [{"min": 116000, "max": 174000, "currency": "USD", "unit": None}])


class Independence(unittest.TestCase):
    def test_checker_does_not_import_the_producer(self):
        forbidden = {"greenhouse", "compare", "textnorm", "filter"}
        for name in ("rawread.py", "checks.py", "audit.py"):
            tree = ast.parse((HERE / "agent4" / name).read_text())
            mods = {a.name.split(".")[-1] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            mods |= {(n.module or "").split(".")[-1] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            mods |= {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
            self.assertFalse(mods & forbidden, f"{name} imports {mods & forbidden}")


if __name__ == "__main__":
    unittest.main()
