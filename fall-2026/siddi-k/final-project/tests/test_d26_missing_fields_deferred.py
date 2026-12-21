"""Siddi, D26 item 1 (2026-12-20): "Missing title or location: I prefer deferral because incomplete information doesn't
necessarily make a posting unsuitable. It should be reconsidered when the missing information becomes available."

Before this, `classify` refused a posting with no title or location (JS5 APPROVAL.md §4a). The other three D26
decisions keep the code as it is, and are guarded here:
- unknown liveness with both judges rejecting is refused;
- work-authorization or legal wording is escalated;
- missing history reads "not recorded".

Placement, Claude's choice, for Siddi to confirm: the check comes after "confirmed gone", so a posting known to be
closed is still refused when a field is missing too. All data is synthetic. Written before the change.
Run: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
import contract_helpers as h  # noqa: E402
from js5 import gate, reconsider  # noqa: E402


def status(**kw):
    return gate.classify(h.cand("stripe:7", **kw), h.cfg())


class MissingTitleOrLocationIsDeferred(unittest.TestCase):

    def test_a_missing_title_is_deferred_not_refused(self):
        s, why = status(title=None)
        self.assertEqual(s, "defer", why)
        self.assertIn("missing", why)

    def test_a_missing_location_is_deferred_not_refused(self):
        s, why = status(location="")
        self.assertEqual(s, "defer", why)
        self.assertIn("location", why)

    def test_a_posting_confirmed_gone_is_still_refused(self):
        self.assertEqual(status(title=None, liveness="gone")[0], "refuse")

    def test_once_the_location_arrives_it_can_be_proposed_under_a_new_fingerprint(self):
        first = gate.build_proposal("R1", "2026-12-20", h.BOARDS, [h.cand("stripe:7", location=None)], h.cfg(),
                                    now=gate._now())
        self.assertEqual(first["items"][0]["gate_status"], "defer")
        carried = reconsider.carry_forward(first, {"stripe:7": h.cand("stripe:7")})
        again = gate.build_proposal("R2", "2026-12-20", h.BOARDS, carried, h.cfg(), now=gate._now())
        self.assertEqual(again["items"][0]["gate_status"], "propose")
        self.assertIn("location", [c["field"] for c in again["items"][0]["reconsidered"]["changes"]])
        self.assertNotEqual(again["fingerprint"], first["fingerprint"])


class TheOtherThreeD26DecisionsKeepTheCode(unittest.TestCase):

    def test_unknown_liveness_with_both_judges_rejecting_is_refused(self):
        self.assertEqual(status(liveness="unknown", rules_verdict="reject", claude_verdict="not_relevant")[0], "refuse")

    def test_work_authorization_wording_is_escalated(self):
        self.assertEqual(status(escalation_text="security clearance")[0], "escalate")

    def test_missing_history_reads_not_recorded(self):
        prev = {"run_id": "OLD", "items": [{**{k: v for k, v in h.cand("stripe:7", claude_verdict="not_relevant").items()
                                              if k != "content_sha256"}, "gate_status": "defer", "gate_reason": "x"}]}
        r = reconsider.carry_forward(prev, {"stripe:7": h.cand("stripe:7", claude_verdict="not_relevant")})[0]
        self.assertIn("content_sha256", r["reconsidered"]["not_recorded"])


if __name__ == "__main__":
    unittest.main()
