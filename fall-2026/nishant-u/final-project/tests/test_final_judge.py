"""agent5.final_judge: the final agent's verdict on one posting, used by DELIBERATE-FAILURES.md and the held-out
evaluation. FILTER v2 (agent3.filter, the shipped résumé skills) gives accept / reject / abstain; then the
skip checks of agent5.evaluate (liveness, authorization, location, keyword, filter) give keep / skip / defer.
Nothing here is tuned to the held-out labels. Written before the code; constructed postings only.
"""
import unittest

LONG = " We build dashboards and models with the analytics team every day." * 6


def judge():
    import importlib
    return importlib.import_module("agent5.final_judge")


def gh(title, location="Boston, MA", text="You know Python and SQL." + LONG, i=1):
    return {"id": i, "title": title, "location": {"name": location}, "content": f"&lt;p&gt;{text}&lt;/p&gt;"}


class Verdicts(unittest.TestCase):
    def run_one(self, job, **kw):
        return judge().judge_posting("greenhouse", "faire", job, **kw)

    def test_a_us_data_role_with_skills_is_kept(self):
        r = self.run_one(gh("Data Scientist"))
        self.assertEqual((r["filter"]["verdict"], r["outcome"]), ("accept", "keep"))

    def test_a_role_without_a_role_word_is_skipped_by_the_filter(self):
        r = self.run_one(gh("Marketing Manager", text="Use ChatGPT and Python for campaigns." + LONG))
        self.assertEqual((r["outcome"], r["check"]), ("skip", "filter"))
        self.assertEqual(r["filter"]["rule"], "F1")

    def test_a_non_us_location_is_skipped(self):
        r = self.run_one(gh("Machine Learning Engineer", location="Toronto, ON"))
        self.assertEqual(r["outcome"], "skip")
        self.assertIn("location", r["checks"])

    def test_an_authorization_restriction_is_skipped_with_a_dso_escalation(self):
        r = self.run_one(gh("Data Analyst", text="Python and SQL. Candidates must be authorized to work in the US "
                                                 "without sponsorship." + LONG))
        self.assertEqual((r["outcome"], r["check"]), ("skip", "authorization"))
        self.assertIn("DSO", r["escalate"]["to"])

    def test_a_dead_posting_is_skipped_on_liveness(self):
        r = self.run_one(gh("Data Scientist"), per_job_status=404)
        self.assertEqual((r["outcome"], r["check"]), ("skip", "liveness"))

    def test_a_short_text_makes_the_filter_abstain_and_the_agent_defer(self):
        r = self.run_one(gh("Data Scientist", text="Python."))
        self.assertEqual((r["filter"]["verdict"], r["outcome"]), ("abstain", "defer"))

    def test_the_result_names_the_posting_and_carries_the_constructed_flag(self):
        r = self.run_one(gh("Data Scientist", i=77), constructed=True)
        self.assertEqual(r["key"], "greenhouse:faire:77")
        self.assertTrue(r["constructed"])
        self.assertEqual(r["title"], "Data Scientist")
        self.assertEqual(r["location"], "Boston, MA")

    def test_ashby_postings_are_read_too(self):
        job = {"id": "a-1", "title": "Data Analyst", "location": "US California (Redwood City) - Office",
               "descriptionPlain": "Python and SQL." + LONG}
        r = judge().judge_posting("ashby", "poshmark", job)
        self.assertEqual((r["key"], r["outcome"]), ("ashby:poshmark:a-1", "keep"))


if __name__ == "__main__":
    unittest.main()
