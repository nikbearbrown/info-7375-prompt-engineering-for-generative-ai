"""Review findings #1 and #2, which Anisha judged genuine and chose to fix tests-first (packet/09-audit-note.md, commit d3dce4c).
Written BEFORE the fix; they must fail on the current code.
#1 (her words): "I want the proposal to be displayed before I confirm my approval. The approval must be bound to the exact
    proposal I reviewed."  -> js5.approve.confirm(): only "APPROVE <first 8 characters of the shown fingerprint>" counts.
#2 (her words): "I want the gate to invalidate the previous approval after a failure and refuse its reuse, even when the
    recovered proposal has the same fingerprint."  -> js5.gate.revoke() + decide(..., revoked=...) -> REFUSE."""
import unittest
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30)); NOW = datetime(2026, 12, 21, 8, 0, tzinfo=IST)
T = lambda d: d.isoformat(timespec="seconds")
PROP = {"run": "rf", "run_date": "2026-12-21", "scope": ["greenhouse:stripe"],
        "postings": [{"id": "greenhouse:stripe:1", "title": "Data Analyst", "location": "New York", "text": "SQL."}]}


class Finding1_ConfirmAfterSeeing(unittest.TestCase):
    def setUp(self):
        from js5 import approve, gate
        self.a, self.fp = approve, gate.fingerprint(PROP)

    def test_approve_with_shown_fingerprint_counts(self):
        self.assertEqual(self.a.confirm(self.fp, f"APPROVE {self.fp[:8]}"), "APPROVE")

    def test_plain_approve_without_fingerprint_does_not_count(self):
        self.assertIsNone(self.a.confirm(self.fp, "APPROVE"))

    def test_approve_with_another_fingerprint_does_not_count(self):
        self.assertIsNone(self.a.confirm(self.fp, "APPROVE deadbeef"))

    def test_refuse_and_defer_are_recorded_as_such(self):
        self.assertEqual(self.a.confirm(self.fp, "refuse"), "REFUSE"); self.assertEqual(self.a.confirm(self.fp, "DEFER"), "DEFER")


class Finding2_NoReuseAfterFailure(unittest.TestCase):
    def setUp(self):
        from js5 import gate
        self.g = gate; self.appr = gate.approve(PROP, "Anisha", T(NOW - timedelta(minutes=30)))
        self.live = {"greenhouse:stripe:1": {"result": "live", "at": T(NOW - timedelta(minutes=10))}}

    def test_unrevoked_approval_still_approves(self):
        self.assertEqual(self.g.decide(PROP, self.appr, self.live, set(), T(NOW), revoked=[])["decision"], "APPROVE")

    def test_revoked_approval_refused_even_with_same_fingerprint(self):
        rev = [self.g.revoke(self.appr, "controlled failure caught", T(NOW - timedelta(minutes=5)))]
        d = self.g.decide(PROP, self.appr, self.live, set(), T(NOW), revoked=rev)
        self.assertEqual(d["decision"], "REFUSE"); self.assertTrue(any("revoked" in r for r in d["reasons"]["refuse"]))

    def test_a_fresh_approval_after_revocation_approves(self):
        rev = [self.g.revoke(self.appr, "controlled failure caught", T(NOW - timedelta(minutes=5)))]
        fresh = self.g.approve(PROP, "Anisha", T(NOW - timedelta(minutes=1)))
        self.assertEqual(self.g.decide(PROP, fresh, self.live, set(), T(NOW), revoked=rev)["decision"], "APPROVE")


if __name__ == "__main__": unittest.main()
