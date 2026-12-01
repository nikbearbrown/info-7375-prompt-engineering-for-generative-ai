# Written by Claude Code (Opus 5.5) on 2026-11-27 from PLAN.md v2.1, EVIDENCE-MATRIX.md and PREDICTIONS.md, before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-27 to match PLAN.md v2.2 (decisions 1-18), before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-28 to match PLAN.md v2.3 (second-round decisions 1-10), before implementation.
"""K3 location recomputation from alternative fields: EVIDENCE-MATRIX.md C3 / K3;
PLAN.md section 5, section 8 (disagreement recorded, run continues)."""

import json
import unittest

from _support import block_network, load_fixture, unblock_network
from agent.checks import location

setUpModule = block_network
tearDownModule = unblock_network


class LocationTests(unittest.TestCase):
    def setUp(self):
        self.cases = {c["case"]: c for c in load_fixture("location_conflict.json")["cases"]}

    def run_case(self, name):
        case = self.cases[name]
        recomputed = location.recompute_us(case["posting"], case["provider"])
        self.assertEqual(recomputed["us"], case["expected_us"], name)
        result = location.compare(case["claim_us"], recomputed)
        self.assertEqual(result["result"], case["expected_result"], name)
        return result

    def test_greenhouse_conflict_reports_both_values(self):
        # PLAN.md v2.3 second-round decision 1: "London, England, United Kingdom" has three
        # comma-separated parts and a non-US last part, so it is explicitly not US.
        result = self.run_case("greenhouse_conflict")
        self.assertIs(result["claim"], True)
        self.assertIs(result["recomputed"], False)

    def test_greenhouse_agreement_passes(self):
        self.run_case("greenhouse_agree")

    def test_greenhouse_location_name_is_not_used(self):
        self.run_case("greenhouse_location_name_ignored")

    def test_ashby_postal_address_agreement_passes(self):
        self.run_case("ashby_agree")

    def test_ashby_conflict_is_failed(self):
        result = self.run_case("ashby_conflict")
        self.assertIs(result["recomputed"], False)

    def test_missing_fields_are_insufficient(self):
        self.run_case("ashby_fields_missing")

    # PLAN.md v2.2 decision 12 (section 5 US rule).
    def test_whole_word_country_tokens_are_us(self):
        for name in ("greenhouse_usa_token", "greenhouse_us_token", "greenhouse_usa_long_form"):
            self.run_case(name)

    def test_word_containing_us_is_not_a_us_match(self):
        # "Russia" contains "us"; "Moscow, Russia" has two parts, so v2.3 decision 1 makes it
        # insufficient, not US and not "not US".
        self.run_case("greenhouse_word_containing_us_russia")

    def test_city_only_is_insufficient_and_never_us(self):
        # "Austin" contains "us"; location.name says United States but is not used.
        self.run_case("greenhouse_city_only_austin")

    def test_state_only_or_city_and_state_only_is_insufficient(self):
        for name in ("greenhouse_state_only", "greenhouse_city_and_state_only", "ashby_city_and_state_only"):
            self.run_case(name)

    def test_mixed_us_and_non_us_is_us_with_both_as_evidence(self):
        for name in ("greenhouse_mixed_us_and_non_us", "ashby_secondary_country_us"):
            self.run_case(name)
            case = self.cases[name]
            evidence = json.dumps(location.recompute_us(case["posting"], case["provider"])["evidence"])
            for value in case["expected_evidence"]:
                self.assertIn(value, evidence, name)

    # PLAN.md v2.3 second-round decision 1: not US only with explicit country evidence.
    def test_two_part_greenhouse_location_without_us_token_is_insufficient(self):
        self.run_case("greenhouse_two_part_non_us")

    def test_ashby_non_us_address_country_is_not_us(self):
        result = self.run_case("ashby_country_united_kingdom")
        self.assertIs(result["claim"], True)
        self.assertIs(result["recomputed"], False)

    # PLAN.md v2.3 second-round decision 2: US tokens are case-sensitive.
    def test_lowercase_us_in_two_part_location_is_insufficient(self):
        self.run_case("greenhouse_lowercase_us_two_part")

    def test_three_part_location_ending_in_lowercase_usa_is_not_us(self):
        # The last part "usa" is not a US token, so three parts make it explicit non-US evidence.
        self.run_case("greenhouse_lowercase_usa_three_part")

    def test_ashby_lowercase_usa_address_country_is_not_us(self):
        self.run_case("ashby_country_lowercase_usa")


if __name__ == "__main__":
    unittest.main()
