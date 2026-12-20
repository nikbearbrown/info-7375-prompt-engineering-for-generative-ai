"""The JS5 stage checks S1–S5 (APPROVAL.md section 6), unit by unit, written by Claude Code before
js5/stage.py existed. The rules are Shreyash's (inputs/answers-round1-2026-12-13.md, A5, A7, C);
how each is read from a posting is Claude Code's design, and these tests pin that design. Every
sentence here is CONSTRUCTED for a test unless it says it is quoted from a real posting."""
import unittest

from js5 import stage
from tests.helpers import load_persona

ALEX = load_persona()


class S1KeywordOnly(unittest.TestCase):
    def test_skills_only_in_a_tech_stack_list_do_not_count(self):
        text = ("You will build great things. Technologies we use (not exhaustive): HTML, TypeScript, "
                "JavaScript, React Python, Django MySQL, Cassandra.")
        self.assertEqual(stage.skills_counted(text, ALEX), [])
        self.assertEqual(stage.s1(text, ALEX).outcome, "skip")

    def test_skills_asked_for_in_the_ad_count(self):
        text = "You are proficient in Python and have experience with modern backend frameworks such as FastAPI."
        self.assertEqual(sorted(stage.skills_counted(text, ALEX)), ["FastAPI", "Python"])
        self.assertEqual(stage.s1(text, ALEX).outcome, "pass")

    def test_react_native_is_not_react(self):
        text = "We maintain SDKs across iOS, Android, React Native, Expo and Flutter. You know SQL well."
        self.assertNotIn("React", stage.skills_counted(text, ALEX))

    def test_open_to_picking_up_new_technologies_is_not_a_requirement(self):
        text = "Curious, and open to picking up new technologies (Python, React, AWS) as the team grows."
        self.assertEqual(stage.skills_counted(text, ALEX), [])

    def test_required_years_in_a_technology_alex_lacks_fails(self):
        # quoted from Klaviyo 7792539003 (Day 3, 2026-12-06)
        text = ("Android-first — 1-3 years of professional Android development experience, ideally including "
                "Kotlin; this is your core strength and primary focus. You know Python and SQL.")
        check = stage.s1(text, ALEX)
        self.assertEqual(check.outcome, "skip")
        self.assertIn("Android", check.detail)

    def test_general_years_of_experience_does_not_fail(self):
        text = "3+ years of professional software engineering experience. Strong Python and SQL."
        self.assertEqual(stage.s1(text, ALEX).outcome, "pass")

    def test_an_or_requirement_naming_one_of_alexs_skills_does_not_fail(self):
        text = "2+ years of experience with Go or Java. You write Python and SQL daily."
        self.assertEqual(stage.s1(text, ALEX).outcome, "pass")

    def test_sql_aliases_count_as_sql(self):
        text = "You have shipped Python services backed by PostgreSQL."
        self.assertEqual(sorted(stage.skills_counted(text, ALEX)), ["Python", "SQL"])


class S2Senior(unittest.TestCase):
    def test_senior_titles_are_skipped(self):
        for title in ("Senior Software Engineer - Growth", "Sr. Software Engineer", "Software Engineer, Senior",
                      "SENIOR BACKEND ENGINEER", "Sr Software Engineer"):
            with self.subTest(title=title):
                self.assertEqual(stage.s2(title).outcome, "skip")

    def test_other_titles_pass(self):
        for title in ("Software Engineer II - Flows Experience", "Product Engineer", "Seniority-free Engineer"):
            with self.subTest(title=title):
                self.assertEqual(stage.s2(title).outcome, "pass")


class S3Authorization(unittest.TestCase):
    def test_cannot_sponsor_is_a_skip(self):
        for s in ("Please note that we are unable to provide visa sponsorship for this role.",
                  "We do not sponsor visas.", "Candidates must be authorized to work in the US without sponsorship.",
                  "Visa sponsorship is not available for this position.", "No sponsorship is offered."):
            with self.subTest(sentence=s):
                self.assertEqual(stage.s3(s).outcome, "skip")

    def test_citizenship_or_clearance_is_a_skip(self):
        for s in ("Must be a U.S. citizen and able to obtain a TS/SCI security clearance.",
                  "U.S. citizenship is required.", "An active Secret clearance is required.",
                  "Applicants must be able to obtain and maintain a security clearance."):
            with self.subTest(sentence=s):
                self.assertEqual(stage.s3(s).outcome, "skip")

    def test_non_discrimination_text_is_not_an_authorization_rule(self):
        # the shape of Klaviyo's real EEO sentence (Day 3)
        s = ("We do not discriminate on the basis of race, ethnicity, citizenship, national origin, color, "
             "religion or religious creed, age, sex.")
        self.assertEqual(stage.s3(s).outcome, "pass")

    def test_an_unclear_authorization_sentence_is_escalated(self):
        for s in ("You must be authorized to work in the United States.",
                  "Visa sponsorship may be considered for exceptional candidates."):
            with self.subTest(sentence=s):
                self.assertEqual(stage.s3(s).outcome, "escalate")

    def test_saying_nothing_passes_and_sponsoring_passes(self):
        self.assertEqual(stage.s3("You will build Python services.").outcome, "pass")
        self.assertEqual(stage.s3("Visa sponsorship is available for this role.").outcome, "pass")


class S4Dead(unittest.TestCase):
    def test_own_page_answers(self):
        self.assertEqual(stage.s4(200).outcome, "pass")
        self.assertEqual(stage.s4(404).outcome, "skip")
        self.assertEqual(stage.s4(410).outcome, "skip")
        self.assertEqual(stage.s4(None).outcome, "hold")   # no own page (Ashby): not checked
        self.assertEqual(stage.s4(503).outcome, "hold")


class S5Residence(unittest.TestCase):
    def test_a_residence_rule_naming_another_state_is_a_skip(self):
        s = "This is a remote role, but you must live in California."
        self.assertEqual(stage.s5(s, ALEX).outcome, "skip")

    def test_massachusetts_or_a_list_with_it_passes(self):
        self.assertEqual(stage.s5("You must reside in Massachusetts.", ALEX).outcome, "pass")
        self.assertEqual(stage.s5("You must reside in one of the following states: Arizona; Massachusetts; Texas.",
                                  ALEX).outcome, "pass")
        self.assertEqual(stage.s5("Hybrid in Boston, MA.", ALEX).outcome, "pass")


if __name__ == "__main__":
    unittest.main()
