"""The gate cases (APPROVAL.md section 8). Every decision here is SYNTHETIC; none is Aditya's.

Times: proposal expiry is 2026-12-13T20:54:51Z (2026-12-06T20:54:51Z + 168 h).
"""
import copy
import shutil
import unittest
from pathlib import Path

from js5.canon import fingerprint
from js5.gate import apply, gate
from tests import helpers as H

EXP = "2026-12-13T20:54:51Z"
TEST_ONLY_HUMAN_REGISTRY = {"reviewers": {"test-only-human-standin": {"name": "TEST-ONLY stand-in (synthetic data, kind human)",
                                                                      "kind": "human", "may": ["approve", "refuse"]}},
                            "never_reviewers": ["claude-code", "js5-agent", "priya-nair"]}


def G(p, d, now=H.BEFORE_EXPIRY, rep="auto", registry=None, production=False, root=None, revocations=()):
    if rep == "auto":
        rep = {"proposal_fingerprint": fingerprint(p), "status": "PASS_WITH_FLAGS", "_synthetic": "test stand-in for check.json"}
    kw = {"root": root} if root else {}
    return gate(p, d, now, check_report=rep, registry=registry or H.SYNTHETIC_REGISTRY, allow_list=H.ALLOW,
                revocations=revocations, production=production, **kw)


class TestGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p, cls.blob = H.proposal()

    def P(self):
        return copy.deepcopy(self.p)

    def test_expiry_is_seven_days_after_first_observation(self):
        self.assertEqual(self.p["expires_utc"], EXP)
        self.assertIn("EST", self.p["expires_local"])

    def test_authorized_unexpired_approval_of_unchanged_proposal(self):
        r = G(self.P(), H.decision(self.p))
        self.assertEqual(r["status"], "APPROVED", r["failed"])

    def test_real_check_report_required_and_bound(self):
        p = self.P()
        rep = H.checked(p, self.blob)
        self.assertEqual(rep["status"], "PASS_WITH_FLAGS")
        self.assertEqual(G(p, H.decision(p), rep=rep)["status"], "APPROVED")
        self.assertEqual(G(p, H.decision(p), rep=None)["status"], "CHECK_MISSING")
        failed = dict(rep, status="FAIL")
        self.assertEqual(G(p, H.decision(p), rep=failed)["status"], "CHECK_FAILED")
        other = dict(rep, proposal_fingerprint="0" * 64)
        self.assertEqual(G(p, H.decision(p), rep=other)["status"], "CHECK_FAILED")

    def test_change_to_one_posting_makes_old_approval_stale(self):
        d = H.decision(self.p)
        changed = self.P()
        wp = next(c for c in changed["covered"][0]["claims"] if c["field"] == "location")
        wp["value"] = wp["value"] + " (edited)"
        r = G(changed, d)
        self.assertEqual(r["status"], "STALE")
        self.assertIn("G4", [f["condition"] for f in r["failed"]])

    def test_change_of_scope_makes_old_approval_stale(self):
        d = H.decision(self.p)
        changed = self.P()
        changed["scope"]["boards"] = changed["scope"]["boards"][:2]
        self.assertEqual(G(changed, d)["status"], "STALE")

    def test_board_outside_allow_list_is_scope_invalid(self):
        p = self.P()
        p["scope"]["boards"].append({"provider": "planted", "board": "js5-planted", "file": "eval/planted/planted_board.json",
                                     "body_sha256": "x", "observed_utc": "2026-12-06T20:54:51Z"})
        r = G(p, H.decision(p))
        self.assertEqual(r["status"], "SCOPE_INVALID")

    def test_expiry_boundary_with_controlled_clock(self):
        p = self.P()
        d = H.decision(p, decided="2026-12-13T20:54:50Z")
        self.assertEqual(G(p, d, now="2026-12-13T20:54:50Z")["status"], "APPROVED")
        self.assertEqual(G(p, d, now=EXP)["status"], "EXPIRED")
        self.assertEqual(G(p, d, now="2026-12-13T20:54:52Z")["status"], "EXPIRED")
        late = H.decision(p, decided=EXP)
        self.assertEqual(G(p, late, now="2026-12-13T21:00:00Z")["status"], "EXPIRED")

    def test_decision_dated_in_the_future_is_invalid(self):
        p = self.P()
        self.assertEqual(G(p, H.decision(p, decided="2026-12-11T00:00:00Z"), now="2026-12-10T00:00:00Z")["status"], "INVALID_DECISION")

    def test_unauthorized_reviewers(self):
        p = self.P()
        for who in ("claude-code", "js5-agent", "priya-nair", "someone-else"):
            self.assertEqual(G(p, H.decision(p, reviewer=who))["status"], "UNAUTHORIZED", who)
        self.assertEqual(G(p, H.decision(p, reviewer="synthetic-observer"))["status"], "UNAUTHORIZED")
        self.assertEqual(G(p, H.decision(p, reviewer="synthetic-observer", outcome="defer"))["status"], "DEFERRED")

    def test_production_registry_refuses_synthetic_decisions(self):
        p = self.P()
        fake = H.decision(p, reviewer="aditya-r", kind="synthetic")
        self.assertEqual(G(p, fake, registry=H.PRODUCTION_REGISTRY, production=True)["status"], "UNAUTHORIZED")
        self.assertEqual(G(p, H.decision(p), registry=H.PRODUCTION_REGISTRY, production=True)["status"], "UNAUTHORIZED")

    def test_refusal_deferral_escalation_are_recorded_outcomes_without_effect(self):
        p = self.P()
        for outcome, status in (("refuse", "REFUSED"), ("defer", "DEFERRED")):
            r = G(p, H.decision(p, outcome=outcome))
            self.assertEqual(r["status"], status)
            self.assertTrue(r["effect"].startswith("none"))
        bad = G(p, H.decision(p, outcome="escalate"))
        self.assertEqual(bad["status"], "INVALID_DECISION")
        esc = G(p, H.decision(p, outcome="escalate", escalate_to="Priya Nair (the candidate)",
                              question="Spend one of your limited Figma applications on a 5+ years role?"))
        self.assertEqual(esc["status"], "ESCALATED")
        with self.assertRaises(PermissionError):
            apply(p, H.decision(p, outcome="refuse"), G(p, H.decision(p, outcome="refuse")))

    def test_no_decision_never_approves(self):
        r = G(self.P(), None)
        self.assertEqual(r["status"], "NO_DECISION")

    def test_blank_template_is_not_a_decision(self):
        p = self.P()
        t = H.decision(p, outcome="", decided="")
        self.assertEqual(G(p, t)["status"], "INVALID_DECISION")

    def test_truthy_strings_do_not_approve(self):
        p = self.P()
        self.assertEqual(G(p, H.decision(p, outcome="yes"))["status"], "INVALID_DECISION")

    def test_coverage_must_match_exactly(self):
        p = self.P()
        d = H.decision(p)
        d["covers"] = d["covers"][:1]
        self.assertEqual(G(p, d)["status"], "COVERAGE_MISMATCH")
        d["covers"] = list(reversed(p["decision_covers"]))
        self.assertEqual(G(p, d)["status"], "COVERAGE_MISMATCH")

    def test_revocation(self):
        p = self.P()
        d = H.decision(p)
        rev = H.decision(p, outcome="revoke", revokes="D-SYNTH-01", decision_id="D-SYNTH-02")
        self.assertEqual(G(p, d, revocations=[rev])["status"], "REVOKED")

    def test_paused_agent_approves_nothing(self):
        root = H.temp_root()
        try:
            (root / "PAUSED").write_text("paused by a test\n")
            p = self.P()
            self.assertEqual(G(p, H.decision(p), root=root)["status"], "PAUSED")
        finally:
            shutil.rmtree(root)

    def test_apply_is_create_only_and_only_after_approval(self):
        """Uses a TEST-ONLY registry whose stand-in has kind 'human' (never in config/reviewers.json), so the
        production path of apply() is exercised. The decision is still SYNTHETIC test data."""
        root = H.temp_root()
        try:
            p = self.P()
            d = H.decision(p, reviewer="test-only-human-standin", kind="human")
            r = G(p, d, root=root, registry=TEST_ONLY_HUMAN_REGISTRY, production=True)
            self.assertEqual(r["status"], "APPROVED", r["failed"])
            first = apply(p, d, r, root=root)
            second = apply(p, d, r, root=root)
            self.assertTrue(first["applied"])
            self.assertFalse(second["applied"])
            self.assertTrue((root / first["path"]).is_file())
        finally:
            shutil.rmtree(root)


class TestReviewFindings(unittest.TestCase):
    """Regression tests for the read-only review of bee196ae (review/REVIEW_2026-12-10.md)."""

    @classmethod
    def setUpClass(cls):
        cls.p, _ = H.proposal()

    def test_rf1_synthetic_approval_can_never_be_applied(self):
        p = copy.deepcopy(self.p)
        d = H.decision(p)
        r = G(p, d)
        self.assertEqual(r["status"], "APPROVED")          # the synthetic registry approves in a test...
        with self.assertRaises(PermissionError):
            apply(p, d, r)                                  # ...but that result can never create the approval file

    def test_rf1_cli_has_no_registry_switch_and_reads_decisions_only_from_decisions(self):
        from js5 import run as js5run
        prop = str(H.ROOT / "out/runs/production/proposal.json")
        self.assertEqual(js5run.main(["gate", prop, "decisions/x.json", "--registry", "eval/synthetic_reviewers.json"]), 2)
        self.assertEqual(js5run.main(["gate", prop, "evidence/controlled_failure/formal/decisions_synthetic/D-SYNTH-PROD.json"]), 2)

    def test_rf2_an_earlier_refusal_blocks_a_later_approval(self):
        p = copy.deepcopy(self.p)
        ref = H.decision(p, outcome="refuse", decision_id="D-SYNTH-REF")
        app = H.decision(p, decision_id="D-SYNTH-APP")
        self.assertEqual(gate(p, app, H.BEFORE_EXPIRY, check_report={"proposal_fingerprint": fingerprint(p), "status": "PASS"},
                              registry=H.SYNTHETIC_REGISTRY, allow_list=H.ALLOW, production=False,
                              prior_decisions=[ref])["status"], "REFUSED_EARLIER")


class TestOverflow(unittest.TestCase):
    """Queue overflow: SYNTHETIC copies of the two real INCLUDE results make an 8-item queue."""

    @classmethod
    def setUpClass(cls):
        res = H.results()
        inc = [r for r in res if r["disposition"] == "INCLUDE"]
        fake = []
        for i in range(8):
            r = copy.deepcopy(inc[i % 2])
            r["key"] = f"greenhouse:figma:SYNTHETIC-{i}"
            r["filter"]["score"] = 20 - i
            fake.append(r)
        cls.res = [r for r in res if r["disposition"] != "INCLUDE"] + fake
        cls.p1, _ = H.proposal(res=copy.deepcopy(cls.res), batch=1)
        cls.p2, _ = H.proposal(res=copy.deepcopy(cls.res), batch=2)

    def test_budget_caps_coverage_and_overflow_is_listed(self):
        self.assertEqual(len(self.p1["covered"]), 5)
        self.assertEqual([o["rank"] for o in self.p1["overflow"]], [6, 7, 8])
        self.assertEqual(self.p1["decision_covers"], [f"greenhouse:figma:SYNTHETIC-{i}" for i in range(5)])

    def test_next_batch_is_a_different_proposal(self):
        self.assertEqual(len(self.p2["covered"]), 3)
        self.assertEqual(len(self.p2["scope"]["earlier_batches"]), 5)
        self.assertNotEqual(fingerprint(self.p1), fingerprint(self.p2))
        self.assertEqual(G(self.p2, H.decision(self.p1))["status"], "STALE")

    def test_an_overflow_item_cannot_ride_on_the_decision(self):
        d = H.decision(self.p1)
        d["covers"] = d["covers"] + ["greenhouse:figma:SYNTHETIC-5"]
        self.assertEqual(G(self.p1, d)["status"], "COVERAGE_MISMATCH")


if __name__ == "__main__":
    unittest.main()
