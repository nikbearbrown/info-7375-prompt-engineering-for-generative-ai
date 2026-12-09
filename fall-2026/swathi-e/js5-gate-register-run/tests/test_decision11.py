# Added on 2026-12-03 in C4 for decision 11, before its gate code.
"""README.md "Implementation choices (2026-12-03)" decision 11 and APPROVAL.md section 4 ESCALATE: approval is
blocked until qualified human review, and the response is recorded (reviewer role, date, summary, decision).
Written by Claude Code (Opus 5.5). All response values below are SEEDED test text, not a real review."""

import unittest

from _support import HOUR, at, block_network, load_fixture, seeded_posting, seeded_run_record, seeded_verdict, \
    unblock_network
from agent import gate

setUpModule = block_network
tearDownModule = unblock_network

RESPONSE = {"reviewer_role": "university international student advising office (SEEDED)",
            "date": "2026-12-04", "summary": "SEEDED test summary", "decision": "SEEDED test decision"}


def sim(dt):
    return gate.simulated_clock(dt, mode=gate.HISTORICAL_EVALUATION)


class Decision11EscalationResponseTests(unittest.TestCase):
    def setUp(self):
        self.fixture = load_fixture("authorization_seeded.json")
        if seeded_verdict(self.fixture, "pair_a")["verdict"] != "shortlisted":
            self.fail("invalid fixture: pair_a is not shortlisted")
        self.t0 = at(self.fixture["requested_at"])
        self.record = seeded_run_record(self.fixture, ["pair_a"])
        posting = seeded_posting(self.fixture, "pair_a")
        key = gate.posting_key(self.fixture["board"], posting["id"])
        self.proposal = gate.build_proposal(self.record, [key])
        self.evidence = {key: gate.authorization_phrases(posting["content"])}
        self.escalation = gate.approve(self.proposal, self.record, sim(self.t0 + HOUR), gate.OWNER,
                                       gate.fingerprint(self.proposal), self.evidence)

    def respond(self, **changes):
        fields = dict(RESPONSE, **changes)
        return gate.record_escalation_response(self.escalation, sim(self.t0 + 2 * HOUR), **fields)

    def test_escalation_is_the_starting_point(self):
        self.assertEqual(self.escalation["event"], "escalation")
        self.assertEqual(self.escalation["outcome"], gate.ESCALATE)

    def test_response_records_role_date_summary_and_decision(self):
        response = self.respond()
        self.assertEqual(response["event"], "escalation_response")
        self.assertEqual(response["fingerprint"], gate.fingerprint(self.proposal))
        for field, value in RESPONSE.items():
            with self.subTest(field=field):
                self.assertEqual(response[field], value)
        self.assertIsNone(response["expiry"])

    def test_response_with_missing_field_is_refused(self):
        for field in RESPONSE:
            with self.subTest(field=field):
                event = self.respond(**{field: ""})
                self.assertEqual(event["event"], "refusal")
                self.assertEqual(event["outcome"], gate.REFUSE)
                self.assertIn(field, " ".join(event["reasons"]))

    def test_blocked_until_a_response_is_recorded(self):
        self.assertEqual(gate.escalation_status(self.proposal, [self.escalation]), gate.AWAITING_REVIEW)
        again = gate.approve(self.proposal, self.record, sim(self.t0 + 2 * HOUR), gate.OWNER,
                             gate.fingerprint(self.proposal), self.evidence, events=[self.escalation])
        self.assertEqual(again["event"], "escalation")
        self.assertNotEqual(gate.proposal_status(self.proposal, [self.escalation, again], sim(self.t0 + 2 * HOUR), run_record=self.record),
                            gate.APPROVED)

    def test_refused_response_does_not_unblock(self):
        bad = self.respond(summary="")
        self.assertEqual(gate.escalation_status(self.proposal, [self.escalation, bad]), gate.AWAITING_REVIEW)

    def test_recorded_response_ends_the_wait_but_approves_nothing(self):
        response = self.respond()
        self.assertEqual(gate.escalation_status(self.proposal, [self.escalation, response]), gate.RESPONSE_RECORDED)
        # APPROVAL.md 4: the response is recorded before the owner decides whether to create a revised proposal;
        # recording it never approves the escalated proposal.
        self.assertNotEqual(gate.proposal_status(self.proposal, [self.escalation, response], sim(self.t0 + 2 * HOUR), run_record=self.record),
                            gate.APPROVED)

    def test_response_for_another_proposal_does_not_unblock(self):
        response = self.respond()
        response = dict(response, fingerprint="0" * 64)
        self.assertEqual(gate.escalation_status(self.proposal, [self.escalation, response]), gate.AWAITING_REVIEW)


if __name__ == "__main__":
    unittest.main()
