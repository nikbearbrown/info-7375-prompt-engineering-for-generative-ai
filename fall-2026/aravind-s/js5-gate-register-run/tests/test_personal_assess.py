"""PERSONAL.md, Blockers and catches: the five blockers with the posting's own words, and the soft catches.

Every posting here is CONSTRUCTED; sentences marked "seen" copy a wording seen on a real board, as the docstring
of assess.py says, without naming a person.
"""

import unittest
from datetime import date

from job_agent.personal import assess, places

from .personal_helpers import profile

TODAY = date(2026, 11, 20)


def posting(text="A constructed posting.", title="Software Engineer, New Grad", location="San Francisco, CA",
            **extra):
    data = {"title": title, "descriptionPlain": text, "location": location, "employmentType": "FullTime"}
    data.update(extra)
    return data


def judge(text="A constructed posting.", who=None, **fields):
    return assess.assess(posting(text, **fields), who or profile(), TODAY)


def kinds(verdict):
    return [b["blocker"] for b in verdict["blockers"]]


class SponsorshipTest(unittest.TestCase):
    def test_silence_about_sponsorship_is_not_a_blocker(self):
        verdict = judge("You will build payment services in Python.")
        self.assertEqual(verdict["place"], "fits")
        self.assertEqual(kinds(verdict), [])

    def test_explicit_refusals_block_with_the_quoted_sentence(self):
        for sentence in ("We are not able to offer visa sponsorship for this role.",
                         "Candidates must be authorized to work in the US without sponsorship.",
                         "We are unable to sponsor or take over sponsorship of an employment visa for this role, "
                         "at this time.",
                         "This position is not eligible for visa sponsorship.",
                         "Visa sponsorship: No",
                         "Sponsorship is not available for this position.",
                         "This role does not offer visa sponsorship."):
            with self.subTest(sentence=sentence):
                verdict = judge(f"Build things. {sentence}")
                self.assertEqual(verdict["place"], "blocked")
                self.assertEqual(kinds(verdict), ["sponsorship"])
                self.assertEqual(verdict["blockers"][0]["quote"], sentence)

    def test_questions_and_welcomes_are_not_refusals(self):
        for sentence in ("Will you now or in the future require visa sponsorship?",
                         "Are you able to work in the US without sponsorship?",
                         "Whether or not you need sponsorship, we welcome your application.",
                         "No prior experience required; we sponsor visas.",
                         "We do sponsor and take over sponsorship of employment visas for this role.",
                         "Not only do we sponsor visas, we also cover relocation."):
            with self.subTest(sentence=sentence):
                self.assertEqual(kinds(judge(sentence)), [])

    def test_a_refusal_limited_to_other_candidates_or_roles_is_a_catch(self):
        for sentence in ("We're not able to sponsor new H-1B visas for candidates outside the US.",
                         "However, we cannot successfully sponsor a visa for every role and every candidate."):
            with self.subTest(sentence=sentence):
                verdict = judge(sentence)
                self.assertEqual(verdict["place"], "catch")
                self.assertEqual([c["catch"] for c in verdict["catches"]], ["sponsorship"])
                self.assertEqual(verdict["catches"][0]["quote"], sentence)

    def test_a_sponsoring_employer_is_named_as_a_reason_to_apply(self):
        verdict = judge("We do sponsor and take over sponsorship of employment visas for this role.")
        self.assertIn("mentions visa sponsorship", verdict["fits"])


class StatusTest(unittest.TestCase):
    def test_required_status_blocks(self):
        for sentence in ("Must be a U.S. citizen.", "U.S. Person Required",
                         "Applicants must be U.S. persons as defined by ITAR.",
                         "This role requires U.S. citizenship or permanent residency for compliance.",
                         "Active US Security Clearance at or above the Secret level.",
                         "Eligibility and willingness to obtain a US Security clearance."):
            with self.subTest(sentence=sentence):
                verdict = judge(sentence)
                self.assertEqual(kinds(verdict), ["status"], verdict)

    def test_equal_opportunity_wording_is_not_a_requirement(self):
        verdict = judge("We do not discriminate on the basis of race, national origin, citizenship or age.")
        self.assertEqual(verdict["place"], "fits")

    def test_hedged_or_wanted_status_is_a_quoted_catch_not_a_blocker(self):
        for sentence in ("To comply with U.S. export control laws, candidates for this role may need to meet certain "
                         "legal status requirements.",
                         "Active US Security clearance, or eligibility to obtain one, is beneficial but not necessary.",
                         "An active TS security clearance is a plus."):
            with self.subTest(sentence=sentence):
                verdict = judge(sentence)
                self.assertEqual(verdict["place"], "catch")
                self.assertEqual([c["catch"] for c in verdict["catches"]], ["status"])
                self.assertEqual(verdict["catches"][0]["quote"], sentence)

    def test_a_green_card_the_employer_sponsors_is_good_news(self):
        self.assertEqual(judge("We sponsor H-1B visas and green cards.")["place"], "fits")

    def test_import_export_controls_in_electrical_work_are_not_export_control(self):
        self.assertEqual(judge("Develop startup and shutdown sequences with import/export control logic.")["place"],
                         "fits")


class CapTest(unittest.TestCase):
    def test_a_ceiling_below_the_profiles_months_blocks(self):
        for sentence, months in (("You have no more than 18 months of professional experience.", 18),
                                 ("Less than 2 years of industry experience.", 24),
                                 ("2 years or less of experience.", 24),
                                 ("No more than 3 years of full-time experience.", 36)):
            with self.subTest(sentence=sentence):
                verdict = judge(sentence)
                self.assertEqual(kinds(verdict), ["cap"])
                self.assertIn(f"{months} months", verdict["blockers"][0]["why"])

    def test_a_ceiling_above_the_profiles_months_does_not_block(self):
        self.assertEqual(kinds(judge("Less than 5 years of industry experience.")), [])

    def test_a_ceiling_at_the_countable_months_passes_and_one_below_blocks(self):
        two_years = profile(experience__full_time_months=24)  # caps compare with the months that count
        self.assertEqual(kinds(judge("No more than 2 years of full-time experience.", who=two_years)), [])
        self.assertEqual(kinds(judge("Less than two years of engineering experience.", who=two_years)), [])
        self.assertEqual(kinds(judge("No more than 18 months of professional experience.", who=two_years)), ["cap"])

    def test_a_band_is_not_a_ceiling(self):
        verdict = judge("0-2 years of experience building services.")
        self.assertEqual(verdict["place"], "fits")
        self.assertIn('asks "0-2 years"', verdict["fits"])

    def test_a_ceiling_is_not_read_as_years_asked(self):
        verdict = judge("Less than 5 years of industry experience.")
        self.assertFalse(any(c["catch"] == "years" for c in verdict["catches"]))


class GraduationTest(unittest.TestCase):
    def test_a_window_that_ends_before_april_2027_blocks(self):
        for sentence in ("You graduated or will graduate between December 2024 and December 2026.",
                         "Open to 2025 and 2026 graduates.",
                         "For students graduating in Fall 2026.",
                         "Candidates graduating within the next 3 months."):
            with self.subTest(sentence=sentence):
                self.assertEqual(kinds(judge(sentence)), ["graduation"])

    def test_april_2027_or_later_is_fine(self):
        for sentence in ("Graduating between December 2026 and June 2027.",
                         "For students graduating in Fall 2026 or Spring 2027.",
                         "Candidates graduating in April 2027.",
                         "Open to 2026 or 2027 graduates.",
                         "Candidates who graduated in 2024 or later."):
            with self.subTest(sentence=sentence):
                self.assertEqual(kinds(judge(sentence)), [])

    def test_a_past_window_is_a_note_not_a_blocker(self):
        verdict = judge("Finishing a bachelor's or master's degree, or graduated within the past year.")
        self.assertEqual(verdict["place"], "fits")
        self.assertEqual(len(verdict["notes"]), 1)

    def test_a_new_grad_title_for_an_earlier_class_blocks(self):
        verdict = judge(title="Software Engineer, New Grad (2026)")
        self.assertEqual(kinds(verdict), ["graduation"])
        self.assertEqual(verdict["blockers"][0]["field"], "title")
        self.assertEqual(kinds(judge(title="Software Engineer, New Grad (2027)")), [])

    def test_founders_who_graduated_are_not_a_window(self):
        self.assertEqual(kinds(judge("Our founders graduated from the same school in 2015.")), [])


class StartTest(unittest.TestCase):
    def test_immediate_and_early_starts_block(self):
        for sentence in ("You can start immediately.", "The program starts in January 2027.",
                         "You must start by Dec. 2026.", "Start within 30 days of an offer."):
            with self.subTest(sentence=sentence):
                self.assertEqual(kinds(judge(sentence)), ["start"])

    def test_a_later_option_in_the_same_sentence_is_fine(self):
        self.assertEqual(kinds(judge("Start dates in January 2027 or June 2027.")), [])
        self.assertEqual(kinds(judge("Target start dates: January 2027 and onward")), [])

    def test_past_dates_benefits_pay_and_hiring_steps_are_not_start_dates(self):
        for sentence in ("Since our start in March 2024, we have tripled in size.",
                         "Starting January 2027, the company will match a portion of 401(k) contributions.",
                         "The starting salary for 2026 is $120,000.",
                         "We will start reviewing applications in December 2026."):
            with self.subTest(sentence=sentence):
                self.assertEqual(kinds(judge(sentence)), [])

    def test_the_start_month_comes_from_the_profile(self):
        later = profile(availability__earliest_full_time_start="2027-07")
        self.assertEqual(kinds(judge("Start date: June 2027.", who=later)), ["start"])
        self.assertEqual(kinds(judge("Start date: June 2027.")), [])


class LaneAndCatchTest(unittest.TestCase):
    def test_outside_the_lanes(self):
        self.assertEqual(judge(title="Account Executive")["place"], "outside")
        self.assertEqual(judge(title="Sales Engineer")["place"], "outside")
        self.assertIn("Sales", judge(title="Sales Engineer")["why"])

    def test_a_team_name_after_the_comma_does_not_move_a_role_out_of_its_lane(self):
        self.assertEqual(judge(title="Software Engineer, Sales Platform")["place"], "fits")
        self.assertEqual(judge(title="Platform Engineer, Sales Tools")["place"], "fits")

    def test_a_posting_with_no_title_is_cannot_tell_not_judged(self):
        verdict = judge("We are not able to offer visa sponsorship.", title="", _cannot_tell="the posting has no title")
        self.assertEqual((verdict["place"], verdict["why"]), ("outside", "cannot tell: the posting has no title"))
        self.assertEqual(verdict["blockers"], [])

    def test_a_software_role_is_never_outside_because_of_another_word(self):
        self.assertEqual(judge(title="Privacy and Civil Liberties Software Engineer")["place"], "fits")

    def test_role_words_count_in_the_role_part_and_software_words_anywhere(self):
        self.assertEqual(judge(title="FinOps Specialist, Production Engineering")["place"], "outside")
        self.assertEqual(judge(title="New Grad - Software Engineer")["place"], "fits")
        self.assertEqual(judge(title="Product Platform - Product Engineer")["place"], "fits")
        self.assertEqual(judge(title="Senior Consultant - Software")["place"], "outside")
        self.assertEqual(judge(title="Software Quality Assurance Manager")["place"], "outside")
        self.assertEqual(judge(title="Technical Sourcer, Engineering")["place"], "outside")
        self.assertEqual(judge(title="Technical Sourcer, Engineer Hiring")["place"], "outside")
        self.assertEqual(judge(title="Example Venture, AI Growth Engineer (New Grad)")["place"], "fits")
        self.assertEqual(judge("We run Kubernetes storage at scale.",
                               title="High Performance Compute (HPC) Storage Engineer")["place"], "fits")
        self.assertEqual(judge(title="Developer Relations, Platform")["place"], "outside")

    def test_catches_rank_low_with_the_reason_and_are_never_dropped(self):
        cases = {"Senior Software Engineer": "level", "Software Engineer Intern": "internship",
                 "Machine Learning Engineer": "off-target"}
        for title, catch in cases.items():
            with self.subTest(title=title):
                verdict = judge(title=title)
                self.assertEqual(verdict["place"], "catch")
                self.assertIn(catch, [c["catch"] for c in verdict["catches"]])
        verdict = judge("5+ years of experience building distributed systems.")
        self.assertEqual([c["catch"] for c in verdict["catches"]], ["years"])
        self.assertIn("5+ years", verdict["catches"][0]["why"])
        verdict = judge(location="Chicago, IL")
        self.assertEqual([c["catch"] for c in verdict["catches"]], ["location"])

    def test_no_software_word_in_the_title_and_none_of_your_skills_in_the_text_is_a_catch(self):
        for title in ("Controls Engineer, Building Systems", "PCB Layout Engineer",
                      "Environmental Health & Safety Engineer"):  # the kinds seen 2026-12-03
            with self.subTest(title=title):
                verdict = judge("You will own design reviews across our sites.", title=title)
                self.assertEqual(verdict["place"], "catch")
                self.assertEqual([c["catch"] for c in verdict["catches"]], ["not clearly software"])
                self.assertIn("check that it is a software role", verdict["catches"][0]["why"])

    def test_a_software_title_or_one_of_your_skills_is_enough_to_fit(self):
        # Some employers' software postings name no language at all (seen 2026-12-03), so the title is enough.
        for title in ("Software Engineer, Growth", "Forward Deployed Engineer", "Platform Engineer",
                      "Applied AI Engineer"):
            with self.subTest(title=title):
                self.assertEqual(judge("You will build our product.", title=title)["place"], "fits")
        verdict = judge("You will build payment services in Python.", title="Payments Engineer")
        self.assertEqual((verdict["place"], verdict["catches"]), ("fits", []))

    def test_a_blocker_wins_over_a_catch_and_both_are_kept(self):
        verdict = judge("No sponsorship.", title="Senior Software Engineer")
        self.assertEqual(verdict["place"], "blocked")
        self.assertEqual([c["catch"] for c in verdict["catches"]], ["level"])

    def test_skills_found_are_named_and_short_skills_match_case(self):
        verdict = judge("We use Python, Go and Kubernetes. We go above and beyond.")
        self.assertIn("Python, Go, Kubernetes", verdict["fits"])
        self.assertNotIn("Go", "".join(judge("We go above and beyond.")["fits"]))


class PlacesTest(unittest.TestCase):
    def fit(self, **fields):
        return places.fit(posting(**fields), profile())[0]

    def test_places(self):
        self.assertIs(self.fit(location="Remote - US"), True)
        self.assertIs(self.fit(location="United States (Remote)"), True)
        self.assertIs(self.fit(location="NYC"), True)
        self.assertIs(self.fit(location="San Francisco, CA / New York, NY"), True)
        self.assertIs(self.fit(location="Remote"), True)
        self.assertIs(self.fit(location="Remote - Canada"), False)
        self.assertIs(self.fit(location="Cambridge, United Kingdom"), False)
        self.assertIs(self.fit(location="Chicago, IL"), False)
        self.assertIsNone(self.fit(location=None))

    def test_a_remote_posting_with_a_us_address_fits(self):
        data = posting(location="Denver", workplaceType="Remote",
                       address={"postalAddress": {"addressCountry": "United States", "addressRegion": "Colorado",
                                                  "addressLocality": "Denver"}})
        self.assertIs(places.fit(data, profile())[0], True)

    def test_bare_remote_says_the_country_is_not_stated(self):
        verdict = judge(location="Remote")
        self.assertEqual(verdict["place"], "fits")
        self.assertIn("Remote (country not stated)", verdict["notes"])


if __name__ == "__main__":
    unittest.main()
