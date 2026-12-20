"""Gap fixes after the JS5 review (2026-12-14). Written BEFORE the fixes; see notes/gapfix-tests-2026-12-14.txt.

Each test names the review finding (review/claude-review.md) or Mayank's own audit prediction it covers.
Every approval here is SIMULATED (a fixture, not a person). The clock is the fixture T0.
"""
from __future__ import annotations

import json
import unittest
from datetime import timedelta

from tests.helpers import FakeFetch, T0, approve, gh_job, make_proposal, sandbox  # noqa: E402

from js5 import execute as ex, gate  # noqa: E402


class GapFixTests(unittest.TestCase):
    def setUp(self):
        self.root = sandbox()
        self.jobs = [gh_job(301), gh_job(302, title="ML Engineer")]
        self.p = make_proposal(self.root, self.jobs)
        self.fetch = FakeFetch({str(j["id"]): j for j in self.jobs})
        self.run_dir = self.root / "runs" / "t"

    def run_exec(self, d, now=T0 + timedelta(hours=1), allow_simulated=True, fetch=None):
        return ex.execute(self.root, d, self.p, now, fetch or self.fetch, self.run_dir, allow_simulated=allow_simulated)

    # --- finding 1: a SIMULATED (test) approval must not count outside tests -------------------
    def test_simulated_decision_refused_by_default(self):
        r = ex.execute(self.root, approve(self.p), self.p, T0 + timedelta(hours=1), self.fetch, self.run_dir)
        self.assertEqual(r["outcome"], "refused")
        self.assertTrue(any("simulated" in x for x in r["reasons"]), r["reasons"])
        self.assertFalse((self.root / "shortlist").exists())

    def test_missing_simulated_field_refused(self):
        d = approve(self.p); d.pop("simulated")
        r = self.run_exec(d, allow_simulated=False)
        self.assertEqual(r["outcome"], "refused")
        self.assertTrue(any("simulated" in x for x in r["reasons"]), r["reasons"])

    def test_real_decision_shape_still_writes(self):
        d = approve(self.p, simulated=False)
        r = self.run_exec(d, allow_simulated=False)
        self.assertEqual(r["outcome"], "written", r.get("reasons"))

    # --- Mayank's prediction: cheap checks must run before any network request ------------------
    def test_expired_decision_refused_without_network(self):
        r = self.run_exec(approve(self.p), now=T0 + timedelta(hours=25))
        self.assertEqual(r["outcome"], "refused")
        self.assertEqual(self.fetch.calls, [], "an expired approval must cost zero requests")
        self.assertTrue(any("expired" in x for x in r["reasons"]))

    def test_used_decision_refused_without_network(self):
        d = approve(self.p)
        self.assertEqual(self.run_exec(d)["outcome"], "written")
        self.fetch.calls.clear()
        r = self.run_exec(d)
        self.assertEqual(r["outcome"], "refused")
        self.assertEqual(self.fetch.calls, [])

    def test_revoked_decision_refused_without_network(self):
        d = approve(self.p)
        gate.revoked_path(self.root, d["decision_id"]).parent.mkdir(parents=True, exist_ok=True)
        gate.revoked_path(self.root, d["decision_id"]).write_text("{}")
        r = self.run_exec(d)
        self.assertEqual(r["outcome"], "refused")
        self.assertEqual(self.fetch.calls, [])

    def test_wrong_approver_refused_without_network(self):
        r = self.run_exec(approve(self.p, approver="Claude"))
        self.assertEqual(r["outcome"], "refused")
        self.assertEqual(self.fetch.calls, [])

    # --- finding 11: a second valid approval on the same day ------------------------------------
    def test_second_same_day_approval_refused_recorded_and_not_burned(self):
        self.assertEqual(self.run_exec(approve(self.p))["outcome"], "written")
        d2 = approve(self.p, at=T0 + timedelta(minutes=30))
        d2["decision_id"] = d2["decision_id"] + "-second"
        r = self.run_exec(d2, now=T0 + timedelta(hours=2))
        self.assertEqual(r["outcome"], "refused")
        self.assertTrue(any("shortlist" in x for x in r["reasons"]), r["reasons"])
        self.assertTrue((self.run_dir / "execute.json").exists())
        self.assertEqual(json.loads((self.run_dir / "execute.json").read_text())["outcome"], "refused")
        self.assertFalse(gate.is_used(self.root, d2["decision_id"]), "a refused write must not burn the approval")

    # --- finding 12: expiry must not trust a future-dated decided_at ------------------------------
    def test_future_dated_decision_refused(self):
        d = approve(self.p, at=T0 + timedelta(days=3))
        r = self.run_exec(d, now=T0 + timedelta(hours=1))
        self.assertEqual(r["outcome"], "refused")
        self.assertTrue(any("future" in x for x in r["reasons"]), r["reasons"])

    def test_stored_expires_at_is_honoured_when_earlier(self):
        d = approve(self.p)
        d["expires_at"] = gate.fmt_utc(T0 + timedelta(hours=2))
        r = self.run_exec(d, now=T0 + timedelta(hours=3))
        self.assertEqual(r["outcome"], "refused")
        self.assertTrue(any("expired" in x for x in r["reasons"]), r["reasons"])


class RawHashTests(unittest.TestCase):
    """Review finding 5: the fresh check shared the builder's parser. raw_sha256 hashes the board's raw
    content with no parser, so a markup change the text cleaner would hide still voids the approval."""
    def setUp(self):
        self.root = sandbox()
        self.jobs = [gh_job(401), gh_job(402)]
        self.p = make_proposal(self.root, self.jobs)

    def _exec(self, jobs):
        return ex.execute(self.root, approve(self.p), self.p, T0 + timedelta(hours=1),
                          FakeFetch({str(j["id"]): j for j in jobs}), self.root / "runs" / "t", allow_simulated=True)

    def test_items_carry_raw_hash(self):
        self.assertTrue(all(isinstance(it.get("raw_sha256"), str) for it in self.p["items"]))

    def test_markup_only_change_voids(self):
        """Same visible text, different raw HTML: text_sha256 agrees, raw_sha256 does not."""
        j = self.jobs[1]
        changed = {**j, "content": j["content"].replace("&lt;p&gt;", "&lt;p class=&quot;x&quot;&gt;")}
        r = self._exec([self.jobs[0], changed])
        self.assertEqual(r["outcome"], "refused")
        fields = {c["field"] for c in r["changes"]}
        self.assertIn("raw_sha256", fields)
        self.assertNotIn("text_sha256", fields)

    def test_unchanged_raw_still_writes(self):
        self.assertEqual(self._exec(self.jobs)["outcome"], "written")


class RecruitingRuleTests(unittest.TestCase):
    """APPROVAL §12 change 4 (from Mayank's 2026-12-13 words on rule 3: 'a wrong job got passed "People Research
    Scientist" but with advance check this can be prevented'). Rule 4 gains whole-word title words."""
    def setUp(self):
        from tests.test_rules import decide, post
        self.decide, self.post = decide, post

    def test_recruiting_anywhere_in_title_skips(self):
        self.assertEqual(self.decide(self.post(title="People Research Scientist, Recruiting"))["rule"], "4-not-engineering")
        self.assertEqual(self.decide(self.post(title="Recruiting Analytics Data Engineer"))["rule"], "4-not-engineering")

    def test_whole_word_only(self):
        self.assertEqual(self.decide(self.post(title="Research Engineer, Post-Training"))["rule"], "8-keep")

    def test_budget_is_fifty(self):
        import json
        from pathlib import Path
        cfg = json.loads((Path(__file__).resolve().parent.parent / "config/skip-rules.json").read_text())
        self.assertEqual(cfg["budget_items_per_review"], 50)   # APPROVAL §12 change 3 (Mayank, 2026-12-13)


class ReviewSheetTests(unittest.TestCase):
    """Review findings 1-2: the sheet must not hand the approver a ready-to-paste approve line."""
    def test_sheet_does_not_prefill_approve_line(self):
        from pathlib import Path
        from js5 import proposal as prop
        root = Path(__file__).resolve().parent.parent
        p = json.loads((root / "proposals/P-20261210T094826Z-2.json").read_text())   # the real 2026-12-10 proposal
        md = prop.review_md(p)
        self.assertNotIn(f"approve {p['fingerprint'][:12]}`", md)
        self.assertIn(f"**Confirm code: `{p['fingerprint'][:12]}`**", md)   # shown in the header, to be copied by hand
        self.assertNotIn(f"approve {p['fingerprint'][:12]}", md)


if __name__ == "__main__":
    unittest.main()
