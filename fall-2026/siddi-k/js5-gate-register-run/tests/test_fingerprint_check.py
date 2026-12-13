"""Tests for the independent check (check/fingerprint_check.py) and the gate, asked for by Siddi after the 08:54 false
alarm (CONTROLLED-FAILURE.md). The four tests Siddi listed come first, in Siddi's order; the last one replays the
false alarm itself. Fixtures are built with js5.gate only for convenience; the check under test imports nothing from
js4/ or js5/.  Run: python -m unittest discover -s tests -v"""
import copy
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "check"))
import fingerprint_check as fc  # noqa: E402
from js5 import gate  # noqa: E402

T0 = datetime(2026, 12, 13, 11, 31, 45, tzinfo=timezone.utc)
BOARDS = ["stripe:greenhouse", "notion:ashby", "Canva:smartrecruiters"]
CFG = {"attention_budget": 10, "disagreement": "defer"}
ALLOWED = ["Siddi Kommuri"]


def cand(key, **over):
    base = {"key": key, "title": f"Role {key}", "location": "Seattle", "rules_verdict": "keep",
            "claude_verdict": "relevant", "rules_score": 4, "liveness": "live",
            "liveness_checked_at": "2026-12-13T11:30:44+00:00", "escalation_text": None}
    return {**base, **over}


def label(p, what):
    return {"_seeded_change": {"SEEDED": True, "what": what}, **p}


class Scenario(unittest.TestCase):
    """Today's sequence in miniature: a real proposal approved; a seeded copy with one posting gone; that copy
    rebuilt (the gone posting refused) and approved by Siddi later, under the SAME run id."""

    def setUp(self):
        self.real = gate.build_proposal("RUN", "2026-12-13", BOARDS, [cand("stripe:radar"), cand("stripe:revenue")],
                                        CFG, now=T0)
        self.rec_real = gate.record("approve", self.real, "Siddi Kommuri", now=T0 + timedelta(hours=1))
        self.tampered = label(copy.deepcopy(self.real), "radar live -> gone")
        next(x for x in self.tampered["items"] if x["key"] == "stripe:radar")["liveness"] = "gone"
        rebuilt = gate.rebuild(self.tampered, CFG, now=T0 + timedelta(hours=1, minutes=6))
        self.rebuilt = label(rebuilt, "radar live -> gone (rebuilt)")
        self.rec_seeded = gate.record("approve", self.rebuilt, "Siddi Kommuri", now=T0 + timedelta(hours=2))
        self.records = [self.rec_real, self.rec_seeded]
        self.snaps = {self.real["fingerprint"]: self.real, self.rebuilt["fingerprint"]: self.rebuilt}

    def check(self, prop, records=None, snaps=None):
        s = self.snaps if snaps is None else snaps
        return fc.verify(prop, self.records if records is None else records, s.get)

    # --- Siddi's four tests -----------------------------------------------------------------------------------
    def test_1_original_real_proposal_passes(self):
        """Siddi: 'The original real proposal passes.' (with the later seeded approval in the same run's log)"""
        ok, lines = self.check(self.real)
        self.assertTrue(ok, lines)
        self.assertTrue(gate.approval_counts(self.records, self.real, ALLOWED, now=T0 + timedelta(hours=3))[0])

    def test_2_rebuilt_revenue_only_seeded_proposal_passes(self):
        """Siddi: 'The rebuilt Revenue-only seeded proposal passes.'"""
        self.assertEqual(self.rebuilt["shortlist"], ["stripe:revenue"])
        ok, lines = self.check(self.rebuilt)
        self.assertTrue(ok, lines)
        self.assertTrue(gate.approval_counts(self.records, self.rebuilt, ALLOWED, now=T0 + timedelta(hours=3))[0])

    def test_3_tampered_proposal_still_fails(self):
        """Siddi: 'The tampered proposal still fails.' Both the labelled seeded copy and an unlabelled edit in place."""
        ok, lines = self.check(self.tampered)
        self.assertFalse(ok)
        self.assertIn("  changed: stripe:radar liveness: 'live' -> 'gone'", lines)
        in_place = copy.deepcopy(self.real)                       # the real-world version: no label, same file
        next(x for x in in_place["items"] if x["key"] == "stripe:radar")["liveness"] = "gone"
        ok, lines = self.check(in_place)
        self.assertFalse(ok)
        self.assertTrue(any(x.startswith("CAUGHT: the approved fingerprint does not match") for x in lines), lines)
        for p in (self.tampered, in_place):
            self.assertFalse(gate.approval_counts(self.records, p, ALLOWED, now=T0 + timedelta(hours=3))[0])

    def test_4_seeded_approval_cannot_authorize_a_real_proposal(self):
        """Siddi: 'A seeded approval cannot authorize a real proposal.' The hard case: a seeded copy with NO evidence
        change has the real proposal's fingerprint and creation time, so only the kind can tell them apart."""
        twin = label(copy.deepcopy(self.real), "label only, no evidence change")
        rec_twin = gate.record("approve", twin, "Siddi Kommuri", now=T0 + timedelta(hours=1))
        self.assertEqual(rec_twin["fingerprint"], self.real["fingerprint"])
        self.assertTrue(rec_twin["seeded"])
        ok, lines = self.check(self.real, records=[rec_twin], snaps={twin["fingerprint"]: twin})
        self.assertFalse(ok)
        self.assertTrue(any("a seeded approval cannot authorize a real proposal" in x for x in lines), lines)
        counts, why = gate.approval_counts([rec_twin], self.real, ALLOWED, now=T0 + timedelta(hours=2))
        self.assertFalse(counts)
        self.assertIn("a seeded approval cannot authorize a real proposal", why[0])

    # --- the false alarm itself, and the older records ------------------------------------------------------
    def test_false_alarm_replay_old_rule_would_pick_the_seeded_approval(self):
        """08:54: the old check used the NEWEST approval for the run, which is the seeded one."""
        newest = max(self.records, key=lambda r: r["at"])
        self.assertIs(newest, self.rec_seeded)
        self.assertNotEqual(newest["fingerprint"], fc.recompute(self.real))   # what made it cry wolf
        self.assertTrue(self.check(self.real)[0])                              # the new rule does not

    def test_older_records_take_their_kind_from_the_approved_snapshot(self):
        """The two records written before the `seeded` field existed (12:48Z real, 13:54Z seeded) are not rewritten."""
        old_real = {k: v for k, v in self.rec_real.items() if k not in ("seeded", "proposal_created_at")}
        old_seeded = {k: v for k, v in self.rec_seeded.items() if k not in ("seeded", "proposal_created_at")}
        self.assertTrue(self.check(self.real, records=[old_real, old_seeded])[0])
        self.assertTrue(self.check(self.rebuilt, records=[old_real, old_seeded])[0])
        self.assertEqual(fc.facts_of_approval(old_seeded, self.rebuilt)[1], "seeded")


if __name__ == "__main__":
    unittest.main()
