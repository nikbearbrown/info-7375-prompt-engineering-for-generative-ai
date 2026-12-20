"""JS5: the approval gate (APPROVAL.md sections 1-6). Written before jsagent/gate.py."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jsagent import gate

ROOT = Path(__file__).resolve().parent.parent
T0 = datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc)
SCOPE = {"snapshot": "snapshot/2026-12-10", "manifest_sha256": "m" * 64, "filter_version": "FILTER.md v1.4",
         "collected_at": T0.isoformat(), "boards": {"samsara": "observed", "zoox": "observed"}}


def item(i, score=50, text="Build pipelines in Python and SQL."):
    return {"key": f"greenhouse:samsara:{i}", "title": f"Data Engineer {i}", "location": "Boston, MA", "url": f"u{i}",
            "bucket": "kept", "score": score, "auth_text": text}


def proposal(n=3, **kw):
    items = [item(i, score=100 - i) for i in range(1, n + 1)]
    return gate.build_proposal(items, SCOPE, created_at=T0.isoformat(), **kw)


def approval(p, at=T0 + timedelta(hours=1), approver=gate.OWNER, decision="approve", fp=None):
    return {"decision": decision, "fingerprint": fp or gate.fingerprint(p), "approver": approver, "at": at.isoformat(),
            "reviewed": p["review"], "interactive": True}


ALL_LIVE = lambda key: "live"


class TestFingerprint(unittest.TestCase):
    def test_stable_and_ignores_created_at(self):
        p = proposal()
        q = copy.deepcopy(p)
        q["created_at"] = "later"
        self.assertEqual(gate.fingerprint(p), gate.fingerprint(q))

    def test_one_posting_changed_changes_the_fingerprint(self):
        p = proposal()
        q = copy.deepcopy(p)
        q["shortlist"][1]["title"] += " (edited)"
        self.assertNotEqual(gate.fingerprint(p), gate.fingerprint(q))


class TestPredicate(unittest.TestCase):
    def decide(self, p, approvals, now=T0 + timedelta(hours=2), lookup=ALL_LIVE, scope_now=SCOPE):
        return gate.decide(p, approvals, now, lookup, scope_now)

    def test_release_when_everything_holds(self):
        p = proposal()
        d = self.decide(p, [approval(p)])
        self.assertEqual(d["answer"], "release")
        self.assertEqual(d["released"], p["review"])

    def test_no_approval_is_refused(self):
        self.assertEqual(self.decide(proposal(), [])["answer"], "refuse")

    def test_changed_proposal_cannot_ride_an_old_yes(self):
        p = proposal()
        old = approval(p)
        q = copy.deepcopy(p)
        q["shortlist"][0]["score"] += 1
        d = self.decide(q, [old])
        self.assertEqual(d["answer"], "refuse")
        self.assertIn("different proposal", " ".join(d["reasons"]))

    def test_expired_approval_is_refused(self):
        p = proposal()
        d = self.decide(p, [approval(p)], now=T0 + timedelta(hours=1 + 48, minutes=1))
        self.assertEqual(d["answer"], "refuse")
        self.assertIn("expired", " ".join(d["reasons"]))

    def test_proposal_approved_too_late_is_refused(self):
        p = proposal()
        d = self.decide(p, [approval(p, at=T0 + timedelta(hours=49))], now=T0 + timedelta(hours=50))
        self.assertEqual(d["answer"], "refuse")

    def test_scope_change_is_refused(self):
        p = proposal()
        d = self.decide(p, [approval(p)], scope_now=dict(SCOPE, filter_version="FILTER.md v1.5"))
        self.assertEqual(d["answer"], "refuse")
        self.assertIn("scope", " ".join(d["reasons"]))

    def test_only_the_owner_can_approve(self):
        p = proposal()
        self.assertEqual(self.decide(p, [approval(p, approver="Claude")])["answer"], "refuse")
        a = approval(p)
        a["interactive"] = False
        self.assertEqual(self.decide(p, [a])["answer"], "refuse")

    def test_stale_approval_a_posting_gone_at_release_is_refused(self):
        p = proposal()
        gone = p["review"][1]
        d = self.decide(p, [approval(p)], lookup=lambda k: "gone" if k == gone else "live")
        self.assertEqual(d["answer"], "refuse")
        self.assertEqual(d["per_posting"][gone], "gone")
        self.assertEqual(d["released"], [])

    def test_cannot_tell_defers(self):
        p = proposal()
        d = self.decide(p, [approval(p)], lookup=lambda k: "cannot tell")
        self.assertEqual(d["answer"], "defer")
        self.assertEqual(d["released"], [])

    def test_revoked_is_refused(self):
        p = proposal()
        d = self.decide(p, [approval(p), approval(p, at=T0 + timedelta(hours=1, minutes=30), decision="revoke")])
        self.assertEqual(d["answer"], "refuse")

    def test_superseded_by_a_newer_approved_proposal(self):
        p, q = proposal(3), proposal(4)
        d = self.decide(p, [approval(p), approval(q, at=T0 + timedelta(hours=1, minutes=30))])
        self.assertEqual(d["answer"], "refuse")
        self.assertIn("newer", " ".join(d["reasons"]))


class TestAttentionAndAuthorization(unittest.TestCase):
    def test_attention_budget_10(self):
        p = proposal(13)
        self.assertEqual(len(p["review"]), 10)
        self.assertEqual(len(p["next_review"]), 3)
        d = gate.decide(p, [approval(p)], T0 + timedelta(hours=2), ALL_LIVE, SCOPE)
        self.assertEqual(d["released"], p["review"])           # never the unreviewed three

    def test_sponsorship_never_blocks_it_is_information(self):
        # APPROVAL.md v1.1 (Ethan's rule since JS3): sponsorship only informs, and an offer earns points; it never blocks
        cases = {"We are unable to sponsor visas for this role.": "not offered",
                 "Offers are contingent on the legal right to work at the company.": "unclear",
                 "We sponsor H-1B visas for this role.": "offered",
                 "Build pipelines in Python.": "not stated"}
        for text, info in cases.items():
            v = gate.auth_verdict(text)
            self.assertEqual(v["verdict"], "clear", text)
            self.assertEqual(v["sponsorship"], info, text)

    def test_required_clearance_or_citizenship_blocks_preferred_escalates(self):
        self.assertEqual(gate.auth_verdict("What We Require A US security clearance at the Secret designation.")["verdict"], "mismatch")
        self.assertEqual(gate.auth_verdict("Applicants must be U.S. citizens.")["verdict"], "mismatch")
        self.assertEqual(gate.auth_verdict("Ability and willingness to obtain a US security clearance at the Top Secret designation.")["verdict"], "mismatch")
        self.assertEqual(gate.auth_verdict("A security clearance is preferred.")["verdict"], "escalate")
        self.assertEqual(gate.auth_verdict("Candidates with an active Secret or higher clearance are strongly encouraged to apply.")["verdict"], "escalate")

    def test_build_proposal_keeps_sponsorship_cases_skips_mismatch_holds_escalations(self):
        items = [item(1), item(2, text="Offers are contingent on the legal right to work."),
                 item(3, text="We are unable to sponsor visas."), item(4, text="Applicants must be U.S. citizens."),
                 item(5, text="A security clearance is preferred.")]
        p = gate.build_proposal(items, SCOPE, created_at=T0.isoformat())
        self.assertEqual([i["key"] for i in p["shortlist"]], [f"greenhouse:samsara:{i}" for i in (1, 2, 3)])
        self.assertEqual({i["key"]: i["authorization"]["sponsorship"] for i in p["shortlist"]},
                         {"greenhouse:samsara:1": "not stated", "greenhouse:samsara:2": "unclear", "greenhouse:samsara:3": "not offered"})
        self.assertEqual([s["key"] for s in p["skipped"]], ["greenhouse:samsara:4"])
        self.assertEqual([e["key"] for e in p["escalated"]], ["greenhouse:samsara:5"])
        d = gate.decide(p, [approval(p)], T0 + timedelta(hours=2), ALL_LIVE, SCOPE)
        self.assertEqual(d["per_posting"]["greenhouse:samsara:5"], "escalate")
        self.assertNotIn("greenhouse:samsara:5", d["released"])


class TestEscalationAnswers(unittest.TestCase):
    """Review finding B2: an escalated posting must be releasable once the owner records an answer (js5_approve.py --resolve)."""

    def setUp(self):
        items = [item(1), item(5, text="A security clearance is preferred.")]
        self.p = gate.build_proposal(items, SCOPE, created_at=T0.isoformat())
        self.k5 = "greenhouse:samsara:5"

    def resolve(self, ok, approver=gate.OWNER):
        return {"decision": "resolve", "key": self.k5, "answer": "the recruiter said yes" if ok else "the recruiter said no",
                "ok": ok, "fingerprint": gate.fingerprint(self.p), "approver": approver,
                "at": (T0 + timedelta(hours=1, minutes=5)).isoformat(), "interactive": True}

    def decide(self, extra, lookup=ALL_LIVE):
        return gate.decide(self.p, [approval(self.p)] + extra, T0 + timedelta(hours=2), lookup, SCOPE)

    def test_unanswered_escalation_is_held_back(self):
        d = self.decide([])
        self.assertEqual(d["per_posting"][self.k5], "escalate")
        self.assertNotIn(self.k5, d["released"])

    def test_answered_yes_is_released_after_a_liveness_check(self):
        d = self.decide([self.resolve(True)])
        self.assertIn(self.k5, d["released"])
        self.assertEqual(d["per_posting"][self.k5], "live")
        d = self.decide([self.resolve(True)], lookup=lambda k: "gone" if k == self.k5 else "live")
        self.assertEqual(d["answer"], "refuse")

    def test_answered_no_stays_out(self):
        d = self.decide([self.resolve(False)])
        self.assertNotIn(self.k5, d["released"])
        self.assertEqual(d["per_posting"][self.k5], "resolved: not open to Evan")

    def test_an_answer_from_anyone_else_does_not_count(self):
        d = self.decide([self.resolve(True, approver="Claude")])
        self.assertNotIn(self.k5, d["released"])
        self.assertEqual(d["per_posting"][self.k5], "escalate")


class TestApproveScript(unittest.TestCase):
    def test_refuses_without_an_interactive_terminal(self):
        with tempfile.TemporaryDirectory() as t:
            prop = Path(t) / "proposal.json"
            prop.write_text(json.dumps(proposal()))
            log = Path(t) / "approvals.jsonl"
            r = subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / "js5_approve.py"), "--proposal", str(prop),
                                "--approvals", str(log)], input="approve\n", capture_output=True, text=True, timeout=60)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("interactive terminal", r.stdout + r.stderr)
            self.assertFalse(log.exists())


if __name__ == "__main__":
    unittest.main()
