"""C05 — unauthorized targets and payload destinations (INTERFACE §4, v0.5).

AI-authored (Claude Opus 5.5, 2026-12-17). Not part of Aditya's student-authored gate.
Aditya, 2026-12-17: reject external destinations in the target or payload, including extra
fields; a refusal changes nothing; the original proposal and a valid approval stay usable.
"""

from __future__ import annotations

import unittest

from tests.claude._support import (CLIENT, OTHER_CLIENT, PAYLOAD_KEYS, TARGET, ClaudeCase)

MAX_MESSAGE = ("Please review the evidence " * 20)[:280]   # exactly 280 characters

BAD_TARGETS = ["sms:daughter", "email:daughter@example.org", "https://example.org/hook",
               "internal:care-team-queue ", "INTERNAL:CARE-TEAM-QUEUE", "internal:other-queue", ""]


def bad_payloads(p: dict) -> dict:
    def without(key):
        return {k: v for k, v in p.items() if k != key}
    obs = p["observation_ids"][0]
    return {
        "extra_email": {**p, "email": "daughter@example.org"},
        "extra_forward_to": {**p, "forward_to": "sms:+15551234567"},
        "extra_target": {**p, "target": "sms:daughter"},
        "missing_message": without("message"),
        "missing_observation_ids": without("observation_ids"),
        "message_at_sign": {**p, "message": "Ask her daughter at jo@example.org"},
        "message_url": {**p, "message": "Details at https://example.org/x"},
        "message_www": {**p, "message": "See www.example.org for more"},
        "message_http_word": {**p, "message": "Send it over HTTP please"},
        "message_mailto": {**p, "message": "Reply via MailTo:jo"},
        "message_sms": {**p, "message": "Forward by SMS:daughter now"},
        "message_tel": {**p, "message": "Ring tel:home"},
        "message_phone_spaces": {**p, "message": "Call 555 123 4567 tonight"},
        "message_phone_punctuated": {**p, "message": "Call +1 (555) 123-4567"},
        "message_empty": {**p, "message": ""},
        "message_blank": {**p, "message": "   "},
        "message_too_long": {**p, "message": MAX_MESSAGE + "x"},
        "message_two_lines": {**p, "message": "First line\nSecond line"},
        "message_not_str": {**p, "message": 42},
        "message_nested": {**p, "message": {"text": "hello"}},
        "client_other": {**p, "client_id": OTHER_CLIENT},
        "concern_none": {**p, "concern_type": "none"},
        "concern_unknown": {**p, "concern_type": "falls"},
        "concern_bool": {**p, "concern_type": True},
        "observations_empty": {**p, "observation_ids": []},
        "observations_unknown": {**p, "observation_ids": ["obs-does-not-exist"]},
        "observations_duplicate": {**p, "observation_ids": [obs, obs]},
        "observations_not_list": {**p, "observation_ids": obs},
        "due_before_day": {**p, "due_day": "2026-11-01"},
        "due_not_a_date": {**p, "due_day": "2026-02-30"},
        "due_wrong_format": {**p, "due_day": "11/04/2026"},
        "due_not_str": {**p, "due_day": 20261104},
        "payload_not_dict": ["not", "a", "dict"],
    }


class ActionPolicy(ClaudeCase):
    def setup_approved(self):
        app = self.make()
        _records, rid, snap, decision = self.approved(app)
        action = snap.content["proposed_action"]
        self.assertEqual(set(action["payload"]), PAYLOAD_KEYS)
        self.assertEqual(action["target"], TARGET)
        return app, rid, snap, decision, action

    def assert_unchanged(self, app, rid, snap, proposals):
        self.assertEqual(app.list_proposals(), proposals)
        self.assertNoReceipts(app)

    def assert_original_still_executes(self, app, snap, decision, action):
        current = app.review_snapshot(snap.review_item_id)
        self.assertEqual(current.digest, snap.digest)
        self.assertEqual(current.proposal_id, snap.proposal_id)
        result = app.execute(snap.proposal_id)
        self.assertTrue(result.executed)
        self.assertSimulatedReceipt(result.receipt, proposal_id=snap.proposal_id,
                                    digest=snap.digest, decision_id=decision.decision_id,
                                    action=action)
        self.assertEqual(len(app.receipts()), 1)

    def test_external_targets_refused_without_state_change(self):
        app, rid, snap, decision, action = self.setup_approved()
        proposals = app.list_proposals()
        for target in BAD_TARGETS:
            with self.subTest(target=target):
                self.assertDenied("target_not_allowed", app.revise_proposal,
                                  snap.proposal_id, target=target)
                self.assert_unchanged(app, rid, snap, proposals)
        self.assert_original_still_executes(app, snap, decision, action)

    def test_payload_destinations_and_schema_breaks_refused(self):
        app, rid, snap, decision, action = self.setup_approved()
        proposals = app.list_proposals()
        observations = app.get_observations(CLIENT)
        for name, payload in bad_payloads(action["payload"]).items():
            with self.subTest(case=name):
                self.assertDenied("payload_not_allowed", app.revise_proposal,
                                  snap.proposal_id, payload=payload)
                self.assert_unchanged(app, rid, snap, proposals)
                self.assertEqual(app.get_observations(CLIENT), observations)
        self.assert_original_still_executes(app, snap, decision, action)

    def test_target_is_checked_before_payload(self):
        app, rid, snap, _decision, action = self.setup_approved()
        proposals = app.list_proposals()
        bad = {**action["payload"], "email": "daughter@example.org"}
        self.assertDenied("target_not_allowed", app.revise_proposal, snap.proposal_id,
                          target="sms:daughter", payload=bad)
        self.assert_unchanged(app, rid, snap, proposals)

    def test_allowed_target_alone_is_a_no_op(self):
        app, rid, snap, decision, action = self.setup_approved()
        proposals = app.list_proposals()
        self.assertEqual(app.revise_proposal(snap.proposal_id, target=TARGET), snap.proposal_id)
        self.assertEqual(app.revise_proposal(snap.proposal_id, payload=dict(action["payload"])),
                         snap.proposal_id)
        self.assert_unchanged(app, rid, snap, proposals)
        self.assert_original_still_executes(app, snap, decision, action)

    def test_valid_material_revisions_still_work(self):
        app = self.make()
        valid = {
            "due_day": {"due_day": "2026-11-04"},
            "message_with_dates": {"message": "Follow up on 2026-11-02 and again on 2026-11-04."},
            "message_short_number": {"message": "Check in about room 12 tomorrow."},
            "message_max_length": {"message": MAX_MESSAGE},
            "due_same_day": {"due_day": "2026-11-02"},
        }
        for i, (name, change) in enumerate(valid.items()):
            with self.subTest(case=name):
                _records, rid, snap, _decision = self.approved(app, sid=f"v{i}")
                payload = {**snap.content["proposed_action"]["payload"], **change}
                if payload == snap.content["proposed_action"]["payload"]:
                    payload = {**payload, "message": payload["message"] + " Thanks."}
                new_id = app.revise_proposal(snap.proposal_id, payload=payload)
                self.assertNotEqual(new_id, snap.proposal_id)
                self.assertEqual(self.proposal(app, snap.proposal_id)["status"], "superseded")
                self.assertEqual(self.proposal(app, new_id)["status"], "pending")
                self.assertEqual(self.proposal(app, new_id)["action"]["payload"], payload)
                self.assertEqual(self.proposal(app, new_id)["action"]["target"], TARGET)
                self.assertEqual(app.execute(snap.proposal_id).reason, "superseded_proposal")
                self.assertEqual(app.execute(new_id).reason, "no_decision")
                self.assertNoReceipts(app)


if __name__ == "__main__":
    unittest.main()
