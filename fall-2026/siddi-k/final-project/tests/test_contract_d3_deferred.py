"""Contract tests for D3, written from Siddi's words BEFORE any implementation (DECISIONS.md, 2026-12-17 18:32 ET):

    "I want deferred postings to be reconsidered in a fresh run when new evidence becomes available. I want to see
    why they were deferred, what changed, and the updated verdicts and liveness status. If the uncertainty remains,
    keep them deferred. Any reconsidered posting needs fresh approval."

Interfaces these tests assume (to be built): js5/reconsider.py with carry_forward(previous_proposal, fresh) -> the
deferred postings as candidates for the new run, each with a `reconsidered` record {from_run, deferred_reason,
changes, fresh_evidence}; gate.build_proposal() honouring that record; js5.__main__.show() printing it. "Fresh
approval" with real signatures is tested in test_contract_d6_premortem.py. All postings here are synthetic.
"""
import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contract_helpers as h  # noqa: E402
from js5 import gate, reconsider  # noqa: E402
from js5.__main__ import show  # noqa: E402

T1 = "2026-12-19T15:00:00+00:00"   # when the fresh run checked liveness again


def previous_run():
    """R1: one proposed, one deferred for unconfirmed liveness, one deferred for a split verdict."""
    return gate.build_proposal("R1", "2026-12-18", h.BOARDS, [
        h.cand("stripe:101"),
        h.cand("notion:202", liveness="unknown"),
        h.cand("Canva:303", claude_verdict="not_relevant"),
    ], h.cfg(), now=h.T0)


def by_key(prop, key):
    return next(x for x in prop["items"] if x["key"] == key)


def fresh_from(prev, key, **changes):
    """The fresh run's evidence for a posting: its R1 evidence with a new check time and the given changes."""
    old = {k: v for k, v in by_key(prev, key).items() if k not in ("gate_status", "gate_reason")}
    return {**old, "liveness_checked_at": T1, **changes}


class TestD3DeferredPostings(unittest.TestCase):
    def setUp(self):
        self.prev = previous_run()
        self.assertEqual(by_key(self.prev, "notion:202")["gate_status"], "defer")
        self.assertEqual(by_key(self.prev, "Canva:303")["gate_status"], "defer")

    def next_run(self, fresh, budget=10):
        items = reconsider.carry_forward(self.prev, fresh)
        return items, gate.build_proposal("R2", "2026-12-19", h.BOARDS, items,
                                          {**h.cfg(), "attention_budget": budget}, now=h.T0)

    # "reconsidered in a fresh run when new evidence becomes available"
    def test_every_deferred_posting_is_carried_into_the_next_run(self):
        items, _ = self.next_run({})
        self.assertEqual({x["key"] for x in items}, {"notion:202", "Canva:303"})
        for x in items:
            self.assertEqual(x["reconsidered"]["from_run"], "R1")

    def test_a_posting_that_is_now_confirmed_live_is_proposed(self):
        _, new = self.next_run({"notion:202": fresh_from(self.prev, "notion:202", liveness="live")})
        self.assertEqual(by_key(new, "notion:202")["gate_status"], "propose")

    # "see why they were deferred, what changed, and the updated verdicts and liveness status"
    def test_shows_why_it_was_deferred_what_changed_and_the_new_status(self):
        _, new = self.next_run({"notion:202": fresh_from(self.prev, "notion:202", liveness="live")})
        x = by_key(new, "notion:202")
        r = x["reconsidered"]
        self.assertEqual(r["deferred_reason"], by_key(self.prev, "notion:202")["gate_reason"])
        self.assertIn({"field": "liveness", "before": "unknown", "after": "live"}, r["changes"])
        self.assertEqual((x["liveness"], x["liveness_checked_at"]), ("live", T1))
        self.assertEqual((x["rules_verdict"], x["claude_verdict"]), ("keep", "relevant"))

    def test_show_prints_a_reconsidered_section(self):
        _, new = self.next_run({"notion:202": fresh_from(self.prev, "notion:202", liveness="live")})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            show(new)
        text = out.getvalue()
        for needle in ("RECONSIDERED", "deferred in R1", "liveness: unknown -> live"):
            self.assertIn(needle, text)

    # "If the uncertainty remains, keep them deferred"
    def test_liveness_still_unconfirmed_stays_deferred(self):
        _, new = self.next_run({"notion:202": fresh_from(self.prev, "notion:202", liveness="unknown")})
        x = by_key(new, "notion:202")
        self.assertEqual(x["gate_status"], "defer")
        self.assertIn("unknown", x["gate_reason"])

    def test_split_verdict_still_split_stays_deferred(self):
        _, new = self.next_run({"Canva:303": fresh_from(self.prev, "Canva:303", rules_score=7)})
        self.assertEqual(by_key(new, "Canva:303")["gate_status"], "defer")

    def test_no_new_evidence_stays_deferred_and_says_so(self):
        """A new check time alone is not new evidence."""
        _, new = self.next_run({"notion:202": fresh_from(self.prev, "notion:202")})
        x = by_key(new, "notion:202")
        self.assertEqual(x["gate_status"], "defer")
        self.assertIn("no new evidence", x["gate_reason"])
        self.assertIn("R1", x["gate_reason"])
        self.assertEqual(x["reconsidered"]["changes"], [])

    def test_a_posting_missing_from_the_fresh_run_stays_deferred(self):
        _, new = self.next_run({})
        for key in ("notion:202", "Canva:303"):
            x = by_key(new, key)
            self.assertEqual(x["gate_status"], "defer", key)
            self.assertFalse(x["reconsidered"]["fresh_evidence"], key)

    def test_a_deferred_posting_now_gone_is_refused_and_stays_visible(self):
        _, new = self.next_run({"notion:202": fresh_from(self.prev, "notion:202", liveness="gone")})
        x = by_key(new, "notion:202")
        self.assertEqual(x["gate_status"], "refuse")
        self.assertEqual(x["reconsidered"]["from_run"], "R1")

    def test_waiting_only_for_the_attention_budget_is_not_uncertainty(self):
        """Deferred because the review was full (not because anything was uncertain): it goes back into review."""
        prev = gate.build_proposal("R1", "2026-12-18", h.BOARDS, [h.cand("stripe:101", rules_score=9),
                                                                   h.cand("stripe:102", rules_score=3)],
                                   {**h.cfg(), "attention_budget": 1}, now=h.T0)
        self.assertEqual(by_key(prev, "stripe:102")["gate_status"], "defer")
        items = reconsider.carry_forward(prev, {"stripe:102": fresh_from(prev, "stripe:102")})
        new = gate.build_proposal("R2", "2026-12-19", h.BOARDS, items, h.cfg(), now=h.T0)
        self.assertEqual(by_key(new, "stripe:102")["gate_status"], "propose")

    # "Any reconsidered posting needs fresh approval"
    def test_a_reconsidered_posting_enters_a_new_shortlist_under_a_new_fingerprint(self):
        _, new = self.next_run({"notion:202": fresh_from(self.prev, "notion:202", liveness="live")})
        self.assertIn("notion:202", new["shortlist"])
        self.assertEqual(new["run_id"], "R2")
        self.assertNotEqual(new["fingerprint"], self.prev["fingerprint"])


if __name__ == "__main__":
    unittest.main()
