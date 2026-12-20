"""TC-01 .. TC-11: the verdict rules end to end (stage 1 -> G1 -> stage 3), offline."""
import unittest

from sponsorscout import verdict as V
from tests.helpers import Env, agree, company, gh_routes, known_gh, lca_row

ALDER = "ALDER ANALYTICS INC"
FILED = [lca_row("ALDER ANALYTICS, INC.")]


def alder_board(jobs, jobs_status=200):
    return gh_routes("alder", "Alder Analytics", jobs, jobs_status)


class VerdictRules(unittest.TestCase):
    def run_one(self, jobs, lca=FILED, titles="", decisions=None, jobs_status=200, llm=None):
        env = Env()
        self.addCleanup(env.__exit__)
        if llm:
            env.llm = llm
        env.full([company(ALDER, titles)], lca, known_gh(ALDER, "alder"), alder_board(jobs, jobs_status), decisions)
        return env, env.verdicts()[ALDER], env.card(ALDER)

    def test_TC01_apply_tailor_with_full_card(self):
        env, v, card = self.run_one([{"title": "Data Analyst", "location": "New York, NY"}])
        self.assertEqual((v["verdict"], v["rule"]), ("APPLY-TAILOR", 2))
        r = card["recent_h1b_filings"][0]
        self.assertEqual((r["VISA_CLASS"], r["CASE_STATUS"], r["DECISION_DATE"]), ("H-1B", "Certified", "2026-08-15"))
        self.assertTrue(r["CASE_NUMBER"])
        b = card["boards"][0]
        self.assertEqual(b["board_url"], "https://boards.greenhouse.io/alder")
        self.assertEqual(len(b["evidence_sha256"]), 64)
        p = card["postings"][0]
        self.assertEqual((p["title"], p["location"]), ("Data Analyst", "New York, NY"))
        for rule in ("title_rule", "years_rule", "location_rule", "exclusion_rule"):
            self.assertIn(rule, p)
        self.assertEqual(card["warning"], V.WARNING)

    def test_TC02_apply_through_h(self):
        env, v, card = self.run_one([{"title": "Data Analyst"}], lca=[], titles="Data Analyst; Software Engineer")
        self.assertEqual((v["verdict"], v["rule"]), ("APPLY-TAILOR", 2))
        self.assertEqual(card["h_entry"], "Data Analyst")
        self.assertEqual(card["recent_filing_count"], 0)

    def test_TC03_posting_without_r_or_h_is_rule_6(self):
        env, v, card = self.run_one([{"title": "Data Analyst"}], lca=[], titles="Software Engineer")
        self.assertEqual((v["verdict"], v["rule"]), ("MANUAL-CHECK", 6))

    def test_TC04_failed_fetch_is_rule_1(self):
        env, v, card = self.run_one([{"title": "Data Analyst"}], jobs_status=500)
        self.assertEqual((v["verdict"], v["rule"]), ("MANUAL-CHECK", 1))
        self.assertTrue(any("fetch failed" in x for x in card["manual_check"]["fetch_problems"]))

    def test_TC05_llm_disagreement_is_rule_1(self):
        from tests.helpers import StubLLM
        import json
        stub = StubLLM(second=lambda payload: {"raw_text": json.dumps({"postings": agree(
            payload, flip={payload["postings"][1]["id"]})}), "call_error": None, "timed_out": False})
        env, v, card = self.run_one([{"title": "Data Analyst"}, {"title": "Data Engineer"}], llm=stub)
        self.assertEqual((v["verdict"], v["rule"]), ("MANUAL-CHECK", 1))
        self.assertTrue(card["manual_check"]["llm_disagreement"])

    def test_TC06_skip_when_every_relevant_posting_is_excluded(self):
        env, v, card = self.run_one([{"title": "Data Engineer", "text": "We do not sponsor visas."},
                                     {"title": "Account Executive", "text": "Sell things."}])
        self.assertEqual((v["verdict"], v["rule"]), ("SKIP", 3))

    def test_TC07_rule_2_before_rule_3(self):
        env, v, card = self.run_one([{"title": "Data Analyst", "text": "We do not sponsor."},
                                     {"title": "Data Engineer", "text": "Build pipelines."}])
        self.assertEqual((v["verdict"], v["rule"]), ("APPLY-TAILOR", 2))

    def test_TC08_network_when_nothing_qualifies(self):
        env, v, card = self.run_one([{"title": "Senior Data Engineer"}, {"title": "Recruiter"}])
        self.assertEqual((v["verdict"], v["rule"]), ("NETWORK", 4))

    def test_TC09_h_alone_never_gives_network(self):
        env, v, card = self.run_one([{"title": "Senior Data Engineer"}], lca=[], titles="Data Analyst")
        self.assertEqual((v["verdict"], v["rule"]), ("MANUAL-CHECK", 5))

    def test_TC10_refused_then_deferred_board(self):
        env, v, card = self.run_one([{"title": "Data Analyst"}], decisions={"alder": "r"})
        self.assertEqual((v["verdict"], v["rule"]), ("NETWORK", 7))
        self.assertEqual(card["board_status"], "no approved board")
        self.assertIn("no approved board", card["why"])
        env2, v2, card2 = self.run_one([{"title": "Data Analyst"}], decisions={"alder": "d"})
        self.assertEqual((v2["verdict"], v2["rule"]), ("NETWORK", 7))
        self.assertEqual(card2["board_status"], "board pending")
        self.assertIn("board pending", card2["why"])

    def test_TC11_location_failure_is_ignored_by_rule_3(self):
        env, v, card = self.run_one([{"title": "Data Analyst", "location": "London, UK", "text": "We do not sponsor."}])
        self.assertEqual((v["verdict"], v["rule"]), ("NETWORK", 4))

    def test_TC63_card_quotes_the_years_text(self):
        wordings = ["5-plus years of experience", "Experience: 5yrs", "a decade of experience",
                    "1-plus years of experience", "Experience: 2yrs", "a year of experience"]
        quotes = ["5-plus years", "5yrs", "a decade", "1-plus years", "2yrs", "a year"]
        env, v, card = self.run_one([{"title": "Data Analyst", "text": w} for w in wordings])
        got = [(p["years_rule"]["ok"], p["years_rule"]["quote"]) for p in card["postings"]]
        self.assertEqual(got, [(False, q) for q in quotes[:3]] + [(True, q) for q in quotes[3:]])
        self.assertEqual((v["verdict"], v["rule"]), ("APPLY-TAILOR", 2))

    def test_card_shows_the_worksite_of_each_filing(self):
        """Premortem row 4: two companies with one cleaned name are told apart by the worksite."""
        env, v, card = self.run_one([{"title": "Data Analyst"}])
        r = card["recent_h1b_filings"][0]
        self.assertEqual((r["WORKSITE_CITY"], r["WORKSITE_STATE"]), ("New York", "NY"))
        self.assertIn("worksite New York, NY", env.run.read_bytes("cards.md").decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
