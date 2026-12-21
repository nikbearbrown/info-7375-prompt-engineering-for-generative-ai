"""The gate: fingerprint binding, predicate, single use, expiry, revocation (APPROVAL.md §2-§4, §8).
Every approval here is SIMULATED (a fixture, not a person). The clock is the fixture T0."""
from __future__ import annotations

import copy
import json
import multiprocessing
import os
import unittest
from datetime import timedelta
from pathlib import Path

from tests.helpers import FakeFetch, T0, approve, gh_job, make_proposal, sandbox  # noqa: E402

from js5 import canon, execute as ex, gate  # noqa: E402


def _race_worker(args):
    root, did = args
    if os.environ.get("JS5_WRONG_VERSION", "").startswith("WV3"):   # scripts/wrong_versions.py planted WV3
        from scripts.wrong_versions import wv3_check_then_mark
        return wv3_check_then_mark(root, did, {"by": "race"})
    return gate.consume(root, did, {"by": "race"})


class GateTests(unittest.TestCase):
    def setUp(self):
        self.root = sandbox()
        self.jobs = [gh_job(101), gh_job(102, title="ML Engineer")]
        self.p = make_proposal(self.root, self.jobs)
        self.fetch = FakeFetch({str(j["id"]): j for j in self.jobs})
        self.run_dir = self.root / "runs" / "t"

    def run_exec(self, d, p=None, now=T0 + timedelta(hours=1), fetch=None):
        return ex.execute(self.root, d, p or self.p, now, fetch or self.fetch, self.run_dir, allow_simulated=True)

    # --- fingerprint -------------------------------------------------------------------------
    def test_reordered_keys_same_fingerprint(self):
        reordered = json.loads(json.dumps(self.p, sort_keys=True))
        reordered = dict(reversed(list(reordered.items())))
        self.assertEqual(canon.fingerprint(reordered), canon.fingerprint(self.p))

    def test_extra_field_changes_fingerprint(self):
        """Ch13 L211 wrong version 1: a fingerprint over named fields only would ignore this key."""
        q = copy.deepcopy(self.p); q["environment"] = "production"
        self.assertNotEqual(canon.fingerprint(q), canon.fingerprint(self.p))

    def test_any_value_change_changes_fingerprint(self):
        q = copy.deepcopy(self.p); q["items"][1]["location"] = "Bangalore, India"
        self.assertNotEqual(canon.fingerprint(q), canon.fingerprint(self.p))

    def test_fingerprint_field_itself_excluded(self):
        q = copy.deepcopy(self.p); q["fingerprint"] = "0" * 64
        self.assertEqual(canon.fingerprint(q), canon.fingerprint(self.p))

    # --- the happy path, once ----------------------------------------------------------------
    def test_valid_approval_writes_exactly_one_file(self):
        r = self.run_exec(approve(self.p))
        self.assertEqual(r["outcome"], "written", r.get("reasons"))
        files = list((self.root / "shortlist").glob("approved-*.json"))
        self.assertEqual(len(files), 1)
        body = json.loads(files[0].read_text())
        self.assertEqual([i["id"] for i in body["approved_items"]], ["101", "102"])

    # --- predicate conditions ------------------------------------------------------------------
    def test_approved_string_no_refused(self):
        """Ch13 L211 wrong version 2: a truthiness test lets the string 'no' approve."""
        for bad in ("no", "yes", 1, "true"):
            r = self.run_exec(approve(self.p, approved=bad))
            self.assertEqual(r["outcome"], "refused", bad)
            self.assertTrue(any("approved is" in x for x in r["reasons"]))

    def test_outcome_not_approve_refused(self):
        for o in ("refuse", "defer", "escalate"):
            r = self.run_exec(approve(self.p, outcome=o))
            self.assertEqual(r["outcome"], "refused")

    def test_blank_approver_refused(self):
        for who in ("", "   ", None):
            self.assertEqual(self.run_exec(approve(self.p, approver=who))["outcome"], "refused")

    def test_claude_approver_refused(self):
        for who in ("Claude", "Claude Code", "claude-opus-5-5", "mayank bhadrasen", "Priya Nair"):
            r = self.run_exec(approve(self.p, approver=who))
            self.assertEqual(r["outcome"], "refused", who)

    def test_confirm_mismatch_refused(self):
        r = self.run_exec(approve(self.p, confirm="000000000000"))
        self.assertEqual(r["outcome"], "refused")
        self.assertTrue(any("confirm" in x for x in r["reasons"]))

    def test_silence_approves_nothing(self):
        r = self.run_exec(None)
        self.assertEqual(r["outcome"], "refused")
        self.assertIn("silence", r["reasons"][0])
        self.assertFalse((self.root / "shortlist").exists())

    def test_expired_at_exactly_24h(self):
        d = approve(self.p)
        self.assertEqual(self.run_exec(d, now=T0 + timedelta(hours=24))["outcome"], "refused")
        d2 = approve(self.p)
        self.assertEqual(self.run_exec(d2, now=T0 + timedelta(hours=23, minutes=59, seconds=59))["outcome"], "written")

    def test_time_without_zone_refused(self):
        r = self.run_exec(approve(self.p, decided_at="2026-12-10T12:00:00"))
        self.assertEqual(r["outcome"], "refused")

    def test_revoked_refused(self):
        d = approve(self.p)
        p = gate.revoked_path(self.root, d["decision_id"]); p.parent.mkdir(parents=True, exist_ok=True); p.write_text("{}")
        r = self.run_exec(d)
        self.assertEqual(r["outcome"], "refused")
        self.assertIn("revoked", r["reasons"])

    def test_second_use_refused_and_race_writes_once(self):
        """Ch13 L211 wrong version 3: check-then-mark in two steps lets two workers both write."""
        d = approve(self.p)
        self.assertEqual(self.run_exec(d)["outcome"], "written")
        r2 = self.run_exec(d)
        self.assertEqual(r2["outcome"], "refused")
        self.assertTrue(any("already used" in x for x in r2["reasons"]))
        # the atomic step itself, raced by 8 processes on a fresh decision id
        with multiprocessing.get_context("spawn").Pool(8) as pool:
            wins = pool.map(_race_worker, [(str(self.root), "D-RACE")] * 8)
        self.assertEqual(sum(wins), 1)

    # --- content binding at the effect boundary -------------------------------------------------
    def test_changed_posting_refused_with_diff(self):
        d = approve(self.p)
        changed = copy.deepcopy(self.jobs); changed[1]["updated_at"] = "2026-12-09T09:00:00-05:00"
        changed[1]["content"] = "&lt;p&gt;Now requires security clearance.&lt;/p&gt;"
        r = self.run_exec(d, fetch=FakeFetch({str(j["id"]): j for j in changed}))
        self.assertEqual(r["outcome"], "refused")
        self.assertTrue(any("fingerprint mismatch" in x for x in r["reasons"]))
        fields = {(c["id"], c["field"]) for c in r["changes"]}
        self.assertEqual(fields, {("102", "text_sha256"), ("102", "raw_sha256")})   # raw_sha256 since 2026-12-14 (finding 5); 'updated' no longer binds (APPROVAL.md §12 change 2)
        self.assertFalse((self.root / "shortlist").exists())

    def test_dead_posting_refused(self):
        d = approve(self.p)
        r = self.run_exec(d, fetch=FakeFetch({"101": self.jobs[0]}))
        self.assertEqual(r["outcome"], "refused")
        self.assertIn(("102", "status", "live", "dead (HTTP 404)"), {(c["id"], c["field"], c["approved"], c["now"]) for c in r["changes"]})

    def test_scope_change_refused(self):
        d = approve(self.p)
        f = self.root / "config/skip-rules.json"
        cfg = json.loads(f.read_text()); cfg["budget_items_per_review"] += 1; f.write_text(json.dumps(cfg))   # any scope change
        r = self.run_exec(d)
        self.assertEqual(r["outcome"], "refused")
        self.assertIn("skip_rules_sha256", {c["field"] for c in r["changes"]})

    def test_stored_proposal_edited_after_building_refused(self):
        d = approve(self.p)
        q = copy.deepcopy(self.p); q["items"].append(copy.deepcopy(q["items"][0]))   # an item slipped in, fingerprint not redone
        r = self.run_exec(d, p=q)
        self.assertEqual(r["outcome"], "refused")

    def test_decision_needs_reason_for_refuse_defer_escalate(self):
        for o in ("refuse", "defer"):
            with self.assertRaises(gate.GateError):
                gate.make_decision(proposal_id="P", fingerprint="a" * 64, outcome=o, approver=gate.APPROVER, decided_at=T0)
        with self.assertRaises(gate.GateError):
            gate.make_decision(proposal_id="P", fingerprint="a" * 64, outcome="escalate", approver=gate.APPROVER, decided_at=T0, reason="x", escalate_to="Claude")


if __name__ == "__main__":
    unittest.main()
