"""What a posting's text says about pay and work authorization (jobwatch/postingfacts.py).

Every snippet here is made up for the test; none is copied from a posting. The shapes follow
the saved Nov 24 data (runs/2026-11-24-js3-corpus), surveyed by Claude Code in aggregate on
2026-12-10: ranges like "$190,000 — $230,000 USD", dotted euros, ranges with no currency code,
company figures such as "$5M" that are not pay, and visa, citizenship and clearance sentences
next to other meanings of the same words ("executive sponsorship", "trademark clearance")."""

import unittest

from jobwatch.postingfacts import authorization, pay_ranges


class PayRangesTest(unittest.TestCase):
    def test_a_dollar_range_with_its_code(self):
        text = "Annual base salary: $190,000 — $230,000 USD. Equity is extra."
        [found] = pay_ranges(text)
        self.assertEqual((found.low_cents, found.high_cents, found.currency),
                         (19_000_000, 23_000_000, "USD"))
        self.assertEqual(found.text, "$190,000 — $230,000 USD")
        self.assertEqual(text[found.start:found.end], found.text)

    def test_no_range_means_nothing_found(self):
        self.assertEqual(pay_ranges("Competitive salary and equity."), ())

    def test_figures_written_with_k_m_or_b_are_not_pay(self):
        text = ("We raised $50M, passed $1.5B, serve $1-$5M accounts, give $5-$10k grants "
                "and manage $1-$2B.")
        self.assertEqual(pay_ranges(text), ())

    def test_euro_dots_separate_thousands(self):
        [found] = pay_ranges("Salary €150.000 — €180.000 EUR")
        self.assertEqual((found.low_cents, found.high_cents, found.currency),
                         (15_000_000, 18_000_000, "EUR"))

    def test_a_pound_sign_means_gbp_with_or_without_the_code(self):
        for text in ("£90,000 — £110,000", "£90,000 — £110,000 GBP"):
            with self.subTest(text=text):
                [found] = pay_ranges(text)
                self.assertEqual((found.currency, found.text), ("GBP", text))

    def test_a_euro_sign_alone_means_eur(self):
        [found] = pay_ranges("€60.000 — €70.000")
        self.assertEqual(found.currency, "EUR")

    def test_a_dollar_sign_alone_names_no_currency(self):
        [found] = pay_ranges("The range is $150,000—$180,000.")
        self.assertIsNone(found.currency)
        self.assertEqual(found.text, "$150,000—$180,000")

    def test_canadian_dollars_by_code(self):
        [found] = pay_ranges("$150,000 — $180,000 CAD")
        self.assertEqual(found.currency, "CAD")

    def test_cents_are_kept_exactly(self):
        [found] = pay_ranges("Hourly: $45.50 — $60 USD")
        self.assertEqual((found.low_cents, found.high_cents), (4_550, 6_000))

    def test_to_separates_a_range(self):
        [found] = pay_ranges("$100,000 to $120,000 USD")
        self.assertEqual((found.low_cents, found.high_cents), (10_000_000, 12_000_000))

    def test_several_ranges_come_back_in_text_order(self):
        text = "Zone 1: $120,000 — $140,000 USD. Zone 2: $100,000 — $118,000 USD."
        self.assertEqual([found.low_cents for found in pay_ranges(text)], [12_000_000, 10_000_000])

    def test_a_range_followed_by_million_is_not_pay(self):
        self.assertEqual(pay_ranges("Budgets run $2-$3 million."), ())

    def test_a_high_end_below_the_low_end_is_not_a_range(self):
        self.assertEqual(pay_ranges("$200,000 — $100,000 USD"), ())


class AuthorizationTest(unittest.TestCase):
    def test_no_authorization_words_is_silent(self):
        found = authorization("We build tools for developers. Executive sponsorship helps adoption.")
        self.assertEqual((found.overall, found.statements), ("silent", ()))

    def test_a_plain_sponsorship_sentence_sponsors(self):
        self.assertEqual(authorization("Visa sponsorship: we sponsor visas!").overall, "sponsors")

    def test_sponsorship_with_a_stated_limit_is_hedged(self):
        found = authorization("Visa sponsorship: we sponsor visas! However, we can't sponsor "
                              "visas for every role.")
        self.assertEqual(found.overall, "hedged")
        self.assertEqual([s.kind for s in found.statements], ["sponsors", "hedged"])

    def test_a_visa_sentence_without_a_sponsor_word_is_listed_but_decides_nothing(self):
        found = authorization("We sponsor visas. We can't sponsor visas for every role. "
                              "We will try hard to get you a visa.")
        self.assertEqual([s.kind for s in found.statements], ["sponsors", "hedged", "unclassified"])
        self.assertEqual(found.overall, "hedged")

    def test_needing_no_sponsorship_does_not_sponsor(self):
        text = "Applicants must be authorized to work in the U.S. without the need for visa sponsorship."
        found = authorization(text)
        self.assertEqual(found.overall, "does-not-sponsor")
        [statement] = found.statements
        self.assertEqual(statement.sentence, text)

    def test_refusing_sponsorship_without_the_word_visa(self):
        text = "You must be authorized to work in Canada without sponsorship."
        self.assertEqual(authorization(text).overall, "does-not-sponsor")

    def test_a_citizenship_requirement(self):
        text = "Due to contract obligations, U.S. citizenship is required to access classified data."
        self.assertEqual(authorization(text).overall, "citizen-or-clearance")

    def test_dotted_initials_before_a_capital_do_not_end_a_sentence(self):
        text = "Access requires U.S. Government approval, so U.S. citizenship is required."
        [statement] = authorization(text).statements
        self.assertEqual(statement.sentence, text)

    def test_a_clearance_requirement(self):
        text = "Required: an active Top Secret security clearance."
        self.assertEqual(authorization(text).overall, "citizen-or-clearance")

    def test_a_clearance_preference_is_unclassified_and_ambiguous(self):
        found = authorization("Candidates with an active Secret clearance are encouraged to apply.")
        self.assertEqual([s.kind for s in found.statements], ["unclassified"])
        self.assertEqual(found.overall, "ambiguous")

    def test_clearance_for_some_teams_only_is_not_a_requirement(self):
        found = authorization("Some teams require eligibility for a security clearance, "
                              "though most do not.")
        self.assertEqual(found.overall, "ambiguous")

    def test_saying_no_clearance_is_needed_states_no_restriction(self):
        self.assertEqual(authorization("No security clearance is required.").overall, "silent")

    def test_other_meanings_of_clearance_and_citizen_are_not_statements(self):
        text = "Run trademark clearance for product names. Build citizen services for cities."
        self.assertEqual(authorization(text).overall, "silent")

    def test_sponsoring_and_refusing_together_is_ambiguous(self):
        text = "We sponsor visas. Visa sponsorship is not available for interns."
        self.assertEqual(authorization(text).overall, "ambiguous")

    def test_citizenship_and_no_sponsorship_agree(self):
        text = "U.S. citizenship is required. We do not sponsor visas."
        self.assertEqual(authorization(text).overall, "citizen-or-clearance")

    def test_a_sentence_can_end_before_a_number(self):
        [statement] = authorization("We sponsor visas. 5 years of experience required.").statements
        self.assertEqual(statement.sentence, "We sponsor visas.")

    def test_a_question_mark_ends_a_sentence(self):
        found = authorization("Need a visa? We sponsor visas.")
        self.assertEqual([s.kind for s in found.statements], ["unclassified", "sponsors"])

    def test_each_statement_points_at_its_sentence(self):
        text = "We build tools. We sponsor visas. Join us."
        [statement] = authorization(text).statements
        self.assertEqual(text[statement.start:statement.end], "We sponsor visas.")
        self.assertEqual(statement.sentence, "We sponsor visas.")



class PhrasingsTest(unittest.TestCase):
    """Wordings like those in the Nov 24 survey, plus common variants, rewritten for the test."""

    def assert_overall(self, expected, sentences):
        for sentence in sentences:
            with self.subTest(sentence=sentence):
                self.assertEqual(authorization(sentence).overall, expected)

    def test_ways_of_refusing_sponsorship(self):
        self.assert_overall("does-not-sponsor", [
            "We are unable to sponsor visas for this position.",
            "We cannot sponsor visas.",
            "No visa sponsorship is available.",
            "Work authorization is required; we do not offer sponsorship.",
            "Candidates must be able to work without employer sponsorship.",
        ])

    def test_ways_of_limiting_sponsorship(self):
        self.assert_overall("hedged", [
            "Visa sponsorship is decided case by case.",
            "We may not be able to sponsor a visa for this role.",
            "Visa sponsorship is not guaranteed.",
            "Visa sponsorship depends on the role.",
            "We cannot sponsor visas for all candidates.",
        ])

    def test_ways_of_offering_sponsorship(self):
        self.assert_overall("sponsors", [
            "The company sponsors visas.",
            "We are open to sponsoring visas.",
        ])

    def test_ways_of_requiring_citizenship_or_a_clearance(self):
        self.assert_overall("citizen-or-clearance", [
            "This role requires an active TS/SCI clearance.",
            "Candidates must hold a government clearance.",
            "Active high-level clearance required.",
            "Eligibility for a Secret or higher clearance.",
            "Minimum qualifications: active TS/SCI security clearance.",
            "This work is subject to citizenship-based restrictions.",
            "Applicants must be U.S. citizens.",
            "These roles require a security clearance.",
            "Only applicants eligible for a security clearance will be considered.",
        ])

    def test_a_requirement_for_some_roles_only_is_not_sorted(self):
        self.assert_overall("ambiguous", ["Roles may require a security clearance."])

    def test_another_way_of_saying_no_clearance_is_needed(self):
        self.assert_overall("silent", ["A security clearance is not required."])

    def test_work_authorization_alone_is_unclassified(self):
        self.assert_overall("ambiguous", [
            "Candidates must have the right to work in the UK.",
            "You need full-time work authorization in the US.",
            "A valid work permit is required.",
            "You must be authorized to work in the US.",
        ])


class AfterTheCodeTest(unittest.TestCase):
    """Written after jobwatch/postingfacts.py was committed (7e88e3f2), so it passes on it. The
    statement sweep (evidence/test-runs/sweep_statements.py) found that no test gave the readers
    text ending in spaces or a line break, so no test needed the loop that trims a sentence's end
    (without it, such text never finishes reading)."""

    def test_spaces_and_a_line_break_after_the_last_sentence_are_not_part_of_it(self):
        text = "We build tools. We do not sponsor visas. \n"
        [statement] = authorization(text).statements
        self.assertEqual(statement.sentence, "We do not sponsor visas.")
        self.assertEqual(statement.end, len("We build tools. We do not sponsor visas."))


if __name__ == "__main__":
    unittest.main()
