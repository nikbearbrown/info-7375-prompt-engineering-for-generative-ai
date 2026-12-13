"""Gate tests against APPROVAL.md (section numbers in each docstring). No network, no Claude. Written by Claude after
APPROVAL.md (7a896a78) and before any real proposal existed.  Run: python -m unittest discover -s tests -v"""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js5 import gate  # noqa: E402

T0 = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
BOARDS = ["stripe:greenhouse", "notion:ashby", "Canva:smartrecruiters"]
CFG = {"attention_budget": 10, "disagreement": None}
ALLOWED = ["Siddi Kommuri"]


def cand(n, **over):
    base = {"key": f"stripe:{n}", "title": f"Data Engineer {n}", "location": "San Francisco, CA",
            "rules_verdict": "keep", "claude_verdict": "relevant", "rules_score": 5, "liveness": "live",
            "liveness_checked_at": "2026-12-13T11:00:00+00:00", "escalation_text": None}
    return {**base, **over}


def proposal(cands, cfg=CFG, now=T0):
    return gate.build_proposal("RUN1", "2026-12-13", BOARDS, cands, cfg, now=now)


class Fingerprint(unittest.TestCase):
    def test_same_content_any_order_same_fingerprint(self):
        """§3: the fingerprint is of the content, not of the order it was listed in."""
        self.assertEqual(proposal([cand(1), cand(2)])["fingerprint"], proposal([cand(2), cand(1)])["fingerprint"])

    def test_one_posting_change_changes_fingerprint_and_is_shown(self):
        """§3b: one posting going live -> gone gives a new fingerprint, and the change is shown field by field."""
        before = proposal([cand(1), cand(2)])
        after = proposal([cand(1), cand(2, liveness="gone")])
        self.assertNotEqual(before["fingerprint"], after["fingerprint"])
        self.assertIn({"key": "stripe:2", "field": "liveness", "before": "live", "after": "gone"},
                      gate.changes(before, after))

    def test_recheck_time_is_part_of_the_fingerprint(self):
        """§3a: an old liveness check cannot pass for a current one."""
        self.assertNotEqual(proposal([cand(1)])["fingerprint"],
                            proposal([cand(1, liveness_checked_at="2026-12-13T11:30:00+00:00")])["fingerprint"])


class Predicate(unittest.TestCase):
    def setUp(self):
        self.p = proposal([cand(1), cand(2)])

    def ok(self, recs, p=None, now=T0 + timedelta(hours=1), **kw):
        return gate.approval_counts(recs, p or self.p, ALLOWED, now=now, **kw)

    def test_valid_approval_counts(self):
        """§2a: right approver, right run, matching fingerprint, within 24 hours."""
        counts, why = self.ok([gate.record("approve", self.p, "Siddi Kommuri", now=T0)])
        self.assertTrue(counts, why)

    def test_agent_and_others_cannot_approve(self):
        """§2b: only Siddi; never the agent, never Jordan."""
        for who in ("agent", "Claude", "Jordan Lee"):
            self.assertFalse(self.ok([gate.record("approve", self.p, who, now=T0)])[0], who)

    def test_expires_after_24_hours(self):
        """§1 expiry, §2c."""
        rec = [gate.record("approve", self.p, "Siddi Kommuri", now=T0)]
        self.assertTrue(self.ok(rec, now=T0 + timedelta(hours=23, minutes=59))[0])
        self.assertFalse(self.ok(rec, now=T0 + timedelta(hours=24))[0])

    def test_changed_shortlist_cannot_ride_on_old_yes(self):
        """§3b: approve, then one posting goes gone -> the old approval no longer counts."""
        rec = [gate.record("approve", self.p, "Siddi Kommuri", now=T0)]
        changed = proposal([cand(1), cand(2, liveness="gone")])
        counts, why = self.ok(rec, p=changed)
        self.assertFalse(counts)
        self.assertIn("fingerprint does not match", why[0])

    def test_revoke_and_scope_change(self):
        """§2c: Siddi can revoke; a change in the boards in scope ends the approval."""
        a = gate.record("approve", self.p, "Siddi Kommuri", now=T0)
        r = gate.record("revoke", self.p, "Siddi Kommuri", now=T0 + timedelta(minutes=5))
        self.assertFalse(self.ok([a, r])[0])
        self.assertFalse(self.ok([a], boards_in_scope=BOARDS[:2])[0])

    def test_record_without_matching_run_does_not_count(self):
        """§2a: an approval that does not identify this run does not count."""
        other = {**self.p, "run_id": "RUN0"}
        self.assertFalse(self.ok([gate.record("approve", other, "Siddi Kommuri", now=T0)])[0])


class Classify(unittest.TestCase):
    def status(self, **over):
        return gate.classify(cand(1, **over), {**CFG, "disagreement": "defer"})[0]

    def test_refuse_defer_escalate_propose(self):
        """§4: no, not yet, someone else, and yes-candidate."""
        self.assertEqual(self.status(liveness="gone"), "refuse")
        self.assertEqual(self.status(location=""), "refuse")
        self.assertEqual(self.status(rules_verdict="reject", claude_verdict="not_relevant"), "refuse")
        self.assertEqual(self.status(liveness="unknown"), "defer")          # every Notion posting (APPROVAL §4 note)
        self.assertEqual(self.status(claude_verdict=None), "defer")
        self.assertEqual(self.status(escalation_text="security clearance"), "escalate")
        self.assertEqual(self.status(), "propose")

    def test_split_verdict_needs_siddis_rule(self):
        """APPROVAL.md does not say what a split verdict does: the gate refuses to guess."""
        with self.assertRaises(gate.GateConfigError):
            gate.classify(cand(1, claude_verdict="not_relevant"), {**CFG, "disagreement": None})

    def test_escalation_wording(self):
        """§4c, §5: Jordan is a US citizen, so 'no sponsorship' alone is not escalated; a clearance is."""
        self.assertIsNone(gate.escalation_text("We are unable to sponsor visas for this role."))
        self.assertTrue(gate.escalation_text("An active Secret security clearance is required."))
        self.assertTrue(gate.escalation_text("You must be authorized to work in Canada."))


class AttentionBudget(unittest.TestCase):
    def test_over_budget_waits_for_next_review(self):
        """§6: at most 10 in one review; the rest are deferred, never auto-approved."""
        p = proposal([cand(n) for n in range(12)])
        self.assertEqual(len(p["shortlist"]), 10)
        waiting = [x for x in p["items"] if "attention budget" in x["gate_reason"]]
        self.assertEqual(len(waiting), 2)
        self.assertTrue(all(x["gate_status"] == "defer" for x in waiting))


if __name__ == "__main__":
    unittest.main()
