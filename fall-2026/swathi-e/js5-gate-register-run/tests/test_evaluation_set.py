# Written by Claude Code (Opus 5.5) on 2026-12-03 from APPROVAL.md (commit 9bbce585), before any gate code.
"""The evaluation set: APPROVAL.md section 5.1 cases 1-12, section 5.2 skip rates, section 4 gate outcomes.

Record tests check the case table's verdict predictions against the run record (they need no gate code).
Gate tests put each case into a proposal and check the predicted gate outcome under the simulated
historical clock (the case table's "November 28 data, simulated historical clock").
"""

import copy
import hashlib
import json
import unittest

from _support import (NO_PHRASES, NOV28_RAW_STRIPE, NOV28_REVIEW, block_network, load_run_record,
                      record_posting, unblock_network)
from agent import gate

setUpModule = block_network
tearDownModule = unblock_network

# Case number -> (board, posting ID); 5.1 table.
CASES = {
    1: ("databricks", "6709301002"), 2: ("stripe", "6606581"),
    3: ("databricks", "8829033002"), 4: ("stripe", "8322584"),
    5: ("databricks", "8760167002"), 6: ("databricks", "8899461002"),
    7: ("databricks", "8824171002"), 8: ("databricks", "6866538002"),
    9: ("databricks", "8843577002"),
    10: ("databricks", "8546367002"), 11: ("stripe", "5601881"),
    12: ("stripe", "8128744"),
}
RULES = ("R3", "R4", "R5", "R6")


def failing(posting):
    return [r for r in RULES if posting["rules"][r] == "fail"]


def sim(dt):
    return gate.simulated_clock(dt, mode=gate.HISTORICAL_EVALUATION)


class CaseTableRecordTests(unittest.TestCase):
    """5.1 "Known fact" and "My prediction: verdict" columns, checked against the run record."""

    @classmethod
    def setUpClass(cls):
        cls.record = load_run_record()

    def posting(self, case):
        return record_posting(self.record, *CASES[case])

    def test_cases_1_and_2_absent_from_nov28_listing(self):
        self.assertIsNone(self.posting(1))
        self.assertIsNone(self.posting(2))

    def test_cases_1_and_2_lookup_404_after_a_passing_control(self):
        for case in (1, 2):
            board, pid = CASES[case]
            (k1,) = [b for b in self.record["k1"]["boards"] if b["board"] == board]
            with self.subTest(case=case):
                self.assertEqual(k1["control"]["result"], "passed")
                self.assertEqual(k1["control"]["http_status"], 200)
                (lookup,) = [l for l in k1["lookups"] if str(l["posting_id"]) == pid]
                self.assertEqual(lookup["http_status"], 404)

    def test_cases_3_and_4_rejected_by_r4(self):
        for case in (3, 4):
            with self.subTest(case=case):
                self.assertEqual(self.posting(case)["verdict"], "rejected")
                self.assertEqual(failing(self.posting(case)), ["R4"])

    def test_case_5_rejected_by_r6(self):
        self.assertEqual(self.posting(5)["verdict"], "rejected")
        self.assertEqual(failing(self.posting(5)), ["R6"])

    def test_case_6_rejected_by_r5_and_r6(self):
        self.assertEqual(self.posting(6)["verdict"], "rejected")
        self.assertEqual(failing(self.posting(6)), ["R5", "R6"])

    def test_cases_7_and_8_rejected_by_r3(self):
        for case in (7, 8):
            with self.subTest(case=case):
                self.assertEqual(self.posting(case)["verdict"], "rejected")
                self.assertEqual(failing(self.posting(case)), ["R3"])

    def test_case_9_not_shortlisted_score_4_no_role_match(self):
        p = self.posting(9)
        self.assertEqual(p["verdict"], "not shortlisted")
        self.assertEqual(p["score"], 4)
        self.assertNotEqual(p["rules"]["R1"], "pass")
        self.assertNotEqual(p["rules"]["R2"], "pass")

    def test_cases_10_and_11_cannot_tell_on_r5(self):
        for case in (10, 11):
            with self.subTest(case=case):
                self.assertEqual(self.posting(case)["verdict"], "I cannot tell")
                self.assertEqual(self.posting(case)["rules"]["R5"], "cannot tell")

    def test_case_12_shortlisted_score_5(self):
        self.assertEqual(self.posting(12)["verdict"], "shortlisted")
        self.assertEqual(self.posting(12)["score"], 5)

    def test_should_skip_cases_3_to_9_none_shortlisted(self):
        # 5.2: all seven known should-skip cases are skipped, none incorrectly shortlisted.
        for case in range(3, 10):
            with self.subTest(case=case):
                self.assertIn(self.posting(case)["verdict"], ("rejected", "not shortlisted"))


class Case12DescriptionTests(unittest.TestCase):
    """5.1 case 12: "this remains to be checked against the saved description"."""

    def test_case_12_description_has_no_section_5_5_phrases(self):
        if not NOV28_RAW_STRIPE.is_file():
            self.skipTest("local November 28 raw Stripe listing is absent (local only; REGISTER.md section 1 "
                          "plans its deletion), so the case-12 description cannot be checked")
        body = NOV28_RAW_STRIPE.read_bytes()
        (source,) = [s for s in load_run_record()["sources"] if s["board"] == "stripe"]
        self.assertEqual(hashlib.sha256(body).hexdigest(), source["sha256"], "raw file is not the recorded response")
        (job,) = [j for j in json.loads(body)["jobs"] if str(j["id"]) == "8128744"]
        found = gate.authorization_phrases(job["content"])
        self.assertEqual(found, NO_PHRASES)


class SkipRateTests(unittest.TestCase):
    """5.2 skip rates."""

    def test_full_nov28_run(self):
        result = gate.skip_rate([p["verdict"] for p in load_run_record()["postings"]])
        self.assertEqual(result["skipped"], 1644)
        self.assertEqual(result["evaluated"], 1660)
        self.assertEqual(result["cannot_tell"], 15)
        self.assertEqual(result["shortlisted"], 1)
        self.assertAlmostEqual(result["rate"], 1644 / 1660)
        self.assertEqual(round(100 * result["rate"], 1), 99.0)

    def test_evaluation_set(self):
        record = load_run_record()
        verdicts = [(record_posting(record, *CASES[c]) or {}).get("verdict") for c in sorted(CASES)]
        result = gate.skip_rate(verdicts)
        self.assertEqual(result["skipped"], 7)
        self.assertEqual(result["cannot_tell"], 2)
        self.assertEqual(result["shortlisted"], 1)
        self.assertEqual(result["not_evaluated"], 2)
        self.assertEqual(result["evaluated"], 10)
        self.assertAlmostEqual(result["rate"], 0.7)


class CaseGateOutcomeTests(unittest.TestCase):
    """5.1 "My prediction: gate outcome if in a proposal", applied under the simulated historical clock."""

    @classmethod
    def setUpClass(cls):
        cls.record = load_run_record()

    def decide_case(self, case, evidence=None):
        key = gate.posting_key(*CASES[case])
        proposal = gate.build_proposal(self.record, [key])
        return key, gate.decide(proposal, self.record, sim(NOV28_REVIEW), evidence or {})

    def absent_case_proposal(self, case):
        # Cases 1-2 are not in the run record, so the proposal is case 12's with the absent ID put in.
        board, pid = CASES[case]
        proposal = gate.build_proposal(self.record, [gate.posting_key("stripe", "8128744")])
        proposal = copy.deepcopy(proposal)
        proposal["postings"][0].update(board=board, posting_id=pid)
        return gate.posting_key(board, pid), proposal

    def test_cases_1_and_2_refused_with_evidence_against_availability(self):
        # 5.1 cases 1-2: REFUSE; 4: absent from the saved run records -> REFUSE; the 404 after a passing
        # positive control is recorded as evidence against availability.
        for case in (1, 2):
            key, proposal = self.absent_case_proposal(case)
            result = gate.decide(proposal, self.record, sim(NOV28_REVIEW), {})
            with self.subTest(case=case):
                self.assertEqual(result["outcome"], gate.REFUSE)
                evidence = result["postings"][key]["evidence"]
                self.assertTrue(any(e.get("http_status") == 404 for e in evidence), evidence)

    def test_cases_1_and_2_never_claim_definitely_closed(self):
        # 4: "without claiming they are definitely closed".
        for case in (1, 2):
            key, proposal = self.absent_case_proposal(case)
            result = gate.decide(proposal, self.record, sim(NOV28_REVIEW), {})
            text = json.dumps(result["postings"][key]).lower()
            with self.subTest(case=case):
                self.assertNotIn("closed", text)

    def test_cases_3_to_9_refused(self):
        # 5.1 cases 3-9: REFUSE; 4: a posting whose recorded verdict is "rejected" or "not shortlisted".
        for case in range(3, 10):
            key, result = self.decide_case(case)
            with self.subTest(case=case):
                self.assertEqual(result["outcome"], gate.REFUSE)
                self.assertEqual(result["postings"][key]["outcome"], gate.REFUSE)
                self.assertTrue(result["postings"][key]["reasons"])

    def test_cases_10_and_11_deferred_not_refused(self):
        # 5.1 cases 10-11: DEFER; 4: "I cannot tell" is DEFER, not the general non-shortlisted refusal.
        for case in (10, 11):
            key, result = self.decide_case(case)
            with self.subTest(case=case):
                self.assertEqual(result["outcome"], gate.DEFER)
                self.assertEqual(result["postings"][key]["outcome"], gate.DEFER)

    def test_case_12_approvable_under_valid_simulated_historical_conditions(self):
        # 5.1 case 12. NO_PHRASES is the case-12 description result checked by Case12DescriptionTests.
        key = gate.posting_key(*CASES[12])
        _, result = self.decide_case(12, {key: NO_PHRASES})
        self.assertEqual(result["outcome"], gate.APPROVABLE)


if __name__ == "__main__":
    unittest.main()
