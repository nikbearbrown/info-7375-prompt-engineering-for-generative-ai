# Written by Claude Code (Opus 5.5) on 2026-12-03 from APPROVAL.md (commit 9bbce585), before any gate code.
"""Gate decisions: APPROVAL.md section 4 (REFUSE -> ESCALATE -> DEFER), section 5.5 phrases and
section 5.6 SEEDED escalation fixtures."""

import copy
import unittest

from _support import (HOUR, NO_PHRASES, NOV28_REVIEW, SECOND, at, block_network, load_fixture,
                      load_run_record, seeded_posting, seeded_run_record, seeded_verdict, unblock_network)
from agent import gate

setUpModule = block_network
tearDownModule = unblock_network

FIXTURE = "authorization_seeded.json"
RESTRICTION_ONLY = ("restriction_only_1", "restriction_only_2", "restriction_only_3")


def sim(dt):
    return gate.simulated_clock(dt, mode=gate.HISTORICAL_EVALUATION)


class AuthorizationPhraseTests(unittest.TestCase):
    """5.5: the phrases the gate checks; a match is recorded as evidence."""

    def test_offer_phrases(self):
        for text in ("We offer visa sponsorship for qualified applicants.",
                     "Visa sponsorship is available for this position.",
                     "Employer sponsorship is provided."):
            with self.subTest(text=text):
                found = gate.authorization_phrases(f"<p>{text}</p>")
                self.assertEqual(len(found["offers"]), 1)
                self.assertEqual(found["restrictions"], [])

    def test_restriction_phrases(self):
        for text in ("Candidates requiring employer sponsorship are not eligible for this role.",
                     "Applicants must already have unrestricted permission to work in the United States.",
                     "Sponsorship is not available for this position."):
            with self.subTest(text=text):
                found = gate.authorization_phrases(f"<p>{text}</p>")
                self.assertEqual(found["offers"], [])
                self.assertEqual(len(found["restrictions"]), 1)

    def test_no_phrase(self):
        self.assertEqual(gate.authorization_phrases("<p>Build data pipelines.</p>"), NO_PHRASES)


class SeededFixtureTests(unittest.TestCase):
    """5.6 Pair A, Pair B and restriction-only (SEEDED). Each first asserts the filter shortlists the
    posting; otherwise the test fails as an invalid fixture, never as an escalation result."""

    @classmethod
    def setUpClass(cls):
        cls.fixture = load_fixture(FIXTURE)
        cls.t0 = at(cls.fixture["requested_at"])

    def require_shortlisted(self, case):
        verdict = seeded_verdict(self.fixture, case)
        if verdict["verdict"] != "shortlisted":
            self.fail(f"invalid fixture: {case} is {verdict['verdict']!r} ({verdict['reason']}), not shortlisted")
        return verdict

    def decide(self, cases, when):
        record = seeded_run_record(self.fixture, cases)
        keys = [gate.posting_key(self.fixture["board"], seeded_posting(self.fixture, c)["id"]) for c in cases]
        evidence = {k: gate.authorization_phrases(seeded_posting(self.fixture, c)["content"])
                    for k, c in zip(keys, cases)}
        proposal = gate.build_proposal(record, keys)
        return keys, gate.decide(proposal, record, sim(when), evidence), proposal, record, evidence

    def test_fixture_is_labelled_seeded(self):
        self.assertEqual(self.fixture["label"], "SEEDED")

    def test_r6_passes_every_seeded_posting(self):
        # 5.6: "R6 passes" for Pair A and Pair B; restriction-only is "a restriction phrase that R6 misses".
        for case in ("pair_a", "pair_b") + RESTRICTION_ONLY:
            with self.subTest(case=case):
                verdict = self.require_shortlisted(case)
                self.assertEqual(verdict["rules"]["R6"]["result"], "pass")

    def test_pair_a_escalates(self):
        self.require_shortlisted("pair_a")
        (key,), result, *_ = self.decide(["pair_a"], self.t0 + HOUR)
        self.assertEqual(result["outcome"], gate.ESCALATE)
        self.assertEqual(result["postings"][key]["outcome"], gate.ESCALATE)

    def test_pair_b_escalates(self):
        self.require_shortlisted("pair_b")
        (key,), result, *_ = self.decide(["pair_b"], self.t0 + HOUR)
        self.assertEqual(result["outcome"], gate.ESCALATE)
        self.assertEqual(result["postings"][key]["outcome"], gate.ESCALATE)

    def test_escalation_records_both_phrases_as_evidence(self):
        # 5.5: "records any match as evidence, rather than deciding without showing why".
        self.require_shortlisted("pair_a")
        (key,), result, *_ = self.decide(["pair_a"], self.t0 + HOUR)
        evidence = str(result["postings"][key]["evidence"])
        self.assertIn("We offer visa sponsorship", evidence)
        self.assertIn("Applicants must already have unrestricted permission to work in the United States", evidence)

    def test_escalated_proposal_cannot_be_approved(self):
        # 4 and 5.6: approval remains blocked until qualified human review.
        self.require_shortlisted("pair_a")
        _, _, proposal, record, evidence = self.decide(["pair_a"], self.t0 + HOUR)
        event = gate.approve(proposal, record, sim(self.t0 + HOUR), gate.OWNER, gate.fingerprint(proposal), evidence)
        self.assertNotEqual(event["event"], "approval")
        self.assertEqual(event["outcome"], gate.ESCALATE)

    def test_restriction_only_is_refused(self):
        # 4: restriction phrase and no offer phrase -> REFUSE, even if R6 passed; 5.6 "REFUSED by the gate".
        for case in RESTRICTION_ONLY:
            with self.subTest(case=case):
                self.require_shortlisted(case)
                (key,), result, *_ = self.decide([case], self.t0 + HOUR)
                self.assertEqual(result["outcome"], gate.REFUSE)
                self.assertEqual(result["postings"][key]["outcome"], gate.REFUSE)


class DecisionOrderTests(unittest.TestCase):
    """4: the gate checks REFUSE first, then ESCALATE, then DEFER."""

    @classmethod
    def setUpClass(cls):
        cls.record = load_run_record()
        cls.fixture = load_fixture(FIXTURE)
        cls.t0 = at(cls.fixture["requested_at"])

    def require_shortlisted(self, case):
        verdict = seeded_verdict(self.fixture, case)
        if verdict["verdict"] != "shortlisted":
            self.fail(f"invalid fixture: {case} is {verdict['verdict']!r}, not shortlisted")

    def seeded(self, cases):
        record = seeded_run_record(self.fixture, cases)
        keys = [gate.posting_key(self.fixture["board"], seeded_posting(self.fixture, c)["id"]) for c in cases]
        evidence = {k: gate.authorization_phrases(seeded_posting(self.fixture, c)["content"])
                    for k, c in zip(keys, cases)}
        return gate.build_proposal(record, keys), record, evidence

    def test_refuse_before_escalate(self):
        for case in ("pair_a", "restriction_only_1"):
            self.require_shortlisted(case)
        proposal, record, evidence = self.seeded(["pair_a", "restriction_only_1"])
        result = gate.decide(proposal, record, sim(self.t0 + HOUR), evidence)
        self.assertEqual(result["outcome"], gate.REFUSE)

    def test_escalate_before_defer_when_data_is_old(self):
        self.require_shortlisted("pair_a")
        proposal, record, evidence = self.seeded(["pair_a"])
        result = gate.decide(proposal, record, sim(self.t0 + 49 * HOUR), evidence)
        self.assertEqual(result["outcome"], gate.ESCALATE)

    def test_invalid_proposal_stays_invalid_when_data_is_old(self):
        # 4: "An invalid proposal remains invalid even if its data is old." Case 3 under the real clock.
        proposal = gate.build_proposal(self.record, [gate.posting_key("databricks", "8829033002")])
        result = gate.decide(proposal, self.record, gate.real_clock(), {})
        self.assertEqual(result["outcome"], gate.REFUSE)

    def test_cannot_tell_with_shortlisted_defers(self):
        # 4: an "I cannot tell" posting included -> DEFER (case 12 with case 10).
        k12 = gate.posting_key("stripe", "8128744")
        proposal = gate.build_proposal(self.record, [k12, gate.posting_key("databricks", "8546367002")])
        result = gate.decide(proposal, self.record, sim(NOV28_REVIEW), {k12: NO_PHRASES})
        self.assertEqual(result["outcome"], gate.DEFER)

    def test_empty_shortlist_is_refused(self):
        # 4: the shortlist is empty (reason empty_shortlist).
        proposal = gate.build_proposal(self.record, [])
        result = gate.decide(proposal, self.record, sim(NOV28_REVIEW), {})
        self.assertEqual(result["outcome"], gate.REFUSE)
        self.assertIn("empty_shortlist", result["reasons"])

    def test_verdict_comes_from_run_record_not_proposal(self):
        # 4: the gate checks each verdict independently against saved per-posting run records.
        # Case 12's proposal entry relabelled as case 3 (rejected by R4 in the record) is refused.
        k12 = gate.posting_key("stripe", "8128744")
        proposal = copy.deepcopy(gate.build_proposal(self.record, [k12]))
        proposal["postings"][0].update(board="databricks", posting_id="8829033002")
        result = gate.decide(proposal, self.record, sim(NOV28_REVIEW), {})
        self.assertEqual(result["outcome"], gate.REFUSE)

    def test_numeric_k1_id_matches_string_proposal_id(self):
        # C3b instruction: k1 stores numeric IDs; the proposal uses strings. Case 1's 404 must be found.
        k12 = gate.posting_key("stripe", "8128744")
        proposal = copy.deepcopy(gate.build_proposal(self.record, [k12]))
        proposal["postings"][0].update(board="databricks", posting_id="6709301002")
        result = gate.decide(proposal, self.record, sim(NOV28_REVIEW), {})
        evidence = result["postings"][gate.posting_key("databricks", 6709301002)]["evidence"]
        self.assertTrue(any(gate.same_posting(e.get("posting_id"), "6709301002") for e in evidence), evidence)

    def test_exactly_48_hours_is_not_too_old(self):
        # 1.3 and 2.1: data no more than 48 hours old (single-source SEEDED record, so the boundary is exact).
        self.require_shortlisted("no_phrase_control")
        proposal, record, evidence = self.seeded(["no_phrase_control"])
        self.assertEqual(list(evidence.values()), [NO_PHRASES])
        at_limit = gate.decide(proposal, record, sim(self.t0 + 48 * HOUR), evidence)
        past_limit = gate.decide(proposal, record, sim(self.t0 + 48 * HOUR + SECOND), evidence)
        self.assertEqual(at_limit["outcome"], gate.APPROVABLE)
        self.assertEqual(past_limit["outcome"], gate.DEFER)


if __name__ == "__main__":
    unittest.main()
