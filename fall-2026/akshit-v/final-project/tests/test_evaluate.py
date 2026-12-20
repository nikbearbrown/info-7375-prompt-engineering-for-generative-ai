"""scripts/evaluate.py (CONTRACT §9) on a small fixture run with hand-made labels."""
import importlib.util
import unittest

from sponsorscout import stages, util
from tests.helpers import Env, company, gh_routes, known_gh, lca_row

spec = importlib.util.spec_from_file_location("evaluate", util.ROOT / "scripts" / "evaluate.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)


class Evaluate(unittest.TestCase):
    def setUp(self):
        self.env = env = Env()
        self.addCleanup(env.__exit__)
        companies = [dict(company("Alder Analytics"), set="heldout"), dict(company("Birch Works"), set="heldout"),
                     dict(company("Cedar Labs", "Data Analyst"), set="dev")]
        known, routes = {}, {}
        for n, slug, jobs in [("Alder Analytics", "alder", [{"title": "Data Analyst"}, {"title": "Recruiter"}]),
                              ("Birch Works", "birch", [{"title": "Analytics Engineer I"}]),
                              ("Cedar Labs", "cedar", [{"title": "Data Engineer"}])]:
            known.update(known_gh(n, slug))
            routes.update(gh_routes(slug, n, jobs))
        env.full(companies, [lca_row("Alder Analytics, Inc."), lca_row("Birch Works LLC")], known, routes)
        self.labels = {"_sha256": "x" * 64,
                       "companies": {"Alder Analytics": {"verdict": "APPLY-TAILOR"}, "Birch Works": {"verdict": "APPLY-TAILOR"}},
                       "postings": {"greenhouse:alder:1": {"company": "Alder Analytics", "qualifies": True, "pass1": "check"},
                                    "greenhouse:alder:2": {"company": "Alder Analytics", "qualifies": False, "pass1": "no"},
                                    "greenhouse:birch:1": {"company": "Birch Works", "qualifies": True, "pass1": "check",
                                                           "reason": "entry-level analytics role"}}}

    def test_measures(self):
        rep = ev.evaluate(self.env.run, self.labels, stages.replay(self.env.run, self.env.out / "replays"),
                          [self.env.run.dir])
        pl = rep["pass_line"]
        self.assertEqual((pl["apply_verdicts"], pl["right"], pl["result"]), (1, 1, "cannot judge"))
        ca = rep["company_agreement"]
        self.assertEqual((ca["agree"], ca["of"]), (1, 2))
        self.assertEqual(ca["confusion_label_by_code"]["APPLY-TAILOR"], {"APPLY-TAILOR": 1, "NETWORK": 1})
        pa = rep["posting_agreement"]
        self.assertEqual((pa["agree"], pa["of"], pa["i_yes_code_no"]), (2, 3, 1))
        self.assertEqual(pa["code_misses_by_rule"], {"title": 1})              # premortem row 5, measured
        self.assertEqual((pa["checked_in_full"]["agree"], pa["checked_in_full"]["of"]), (1, 2))  # pass-1 "no" rows left out
        self.assertIn("agree on **1 of 2**", ev.markdown(rep))
        self.assertEqual(rep["coverage"]["dev"]["with_an_approved_board"], 1)
        self.assertEqual(rep["apply_source"], {"from_R": 1, "from_H_only": 1})
        checks = dict(rep["does_not_work_checks"]["checks"])
        self.assertIsNone(checks.pop("APPLY precision not below 9 in 10"))  # fewer than 10 APPLY: not a pass
        self.assertTrue(all(checks.values()))
        self.assertIn("cannot judge", ev.markdown(rep))
        self.assertIn("CANNOT JUDGE: APPLY precision", ev.markdown(rep))

    def test_wilson(self):
        self.assertEqual(ev.wilson(9, 10), [0.596, 0.982])                      # the premortem's row 17 numbers
        self.assertIsNone(ev.wilson(0, 0))


if __name__ == "__main__":
    unittest.main()


class AuditCrossCheck(unittest.TestCase):
    def test_a_found_board_is_matched_to_this_runs_proposal_by_slug(self):
        from sponsorscout import gates
        props = [{"company": "Birch Works", "ats": "greenhouse", "slug": "birch", "posting_count": 0,
                  "board_url": "https://boards.greenhouse.io/birch", "evidence_sha256": "e" * 64}]
        decisions = {gates.board_key(props[0]): {"decision": "refuse"}}
        seen = ev._audit_row({"company": "Birch Works", "board_url": "https://job-boards.greenhouse.io/birch/"},
                             props, decisions)
        self.assertEqual((seen["proposed_in_this_run"], seen["my_g1"], seen["postings_at_fetch"]), (True, "refuse", 0))
        other = ev._audit_row({"company": "Birch Works", "board_url": "https://jobs.ashbyhq.com/birchco"}, props, decisions)
        self.assertFalse(other["proposed_in_this_run"])
