"""The register as a control plane (REGISTER.md), written before js5/ existed.

The real register.json must say what Shreyash decided (inputs/answers-round1*.md). Then: who may pause
and resume, the four serious violations that make the agent stop itself (round 1b, question 3), the
retention lifecycle tested on labelled FIXTURE files (Chapter 14: "Test deletion like any other
behavior"), and a contested posting held back from approval."""
import datetime as dt
import json
import os
import pathlib
import shutil
import tempfile
import unittest

from js5 import gate, register, retention
from tests import js5_fixtures as fx

HERE = pathlib.Path(__file__).resolve().parent.parent


class RealRegisterSaysWhatShreyashDecided(unittest.TestCase):
    def setUp(self):
        self.r = json.loads((HERE / "register.json").read_text())

    def test_owner_approver_pause_resume(self):
        self.assertEqual(self.r["approvers"], ["Shreyash Yadav"])          # A2
        self.assertEqual(self.r["may_pause"], ["Shreyash Yadav"])          # E2 + round 1b q2
        self.assertEqual(self.r["may_resume"], ["Shreyash Yadav"])         # E2
        self.assertIsNone(self.r["maintainer"])                            # round 1b q2: "Nobody yet"

    def test_budget_and_windows(self):
        self.assertEqual(self.r["attention_budget"], 5)                     # A6
        self.assertEqual(self.r["review_minutes"], 15)                      # A6
        self.assertEqual(self.r["approval_life_hours"], 2)                  # A4
        self.assertEqual(self.r["proposal_window_hours"], 2)                # round 1b q1

    def test_retention(self):
        self.assertEqual(self.r["retention_days"], {"raw-postings": 30, "run-outputs": 30,
                                                    "approval-records": 90, "claude-transcripts": 90})  # E1

    def test_never_list_has_his_additions(self):
        never = " | ".join(self.r["never"])
        for word in ("apply", "email", "message", "log in", "upload", "share", "bypass",
                     "change approval", "remove audit"):                      # brief + E3
            with self.subTest(word=word):
                self.assertIn(word, never)

    def test_allowed_hosts_and_action(self):
        self.assertEqual(sorted(self.r["allowed_hosts"]),
                         ["api.ashbyhq.com", "api.lever.co", "boards-api.greenhouse.io"])
        self.assertEqual(self.r["allowed_action"], "add-to-tracker-as-to-apply")  # A1

    def test_contest_route_is_recorded_as_unresolved(self):
        self.assertIsNone(self.r["contest_route"])                          # round 1b q4: "Not set up yet"


class PauseAndResume(unittest.TestCase):
    def setUp(self):
        self.st = fx.make_state()

    def test_only_shreyash_may_pause_by_hand_today(self):
        with self.assertRaises(PermissionError):
            self.st.pause(by="A maintainer", now=fx.NOW, reason="x")
        self.st.pause(by=fx.APPROVER, now=fx.NOW, reason="FIXTURE")
        self.assertTrue(self.st.is_paused())

    def test_the_agent_may_pause_itself_on_a_serious_violation(self):
        self.st.pause(by="js5 (self)", now=fx.NOW, reason="FIXTURE serious", serious=True)
        self.assertTrue(self.st.is_paused())
        self.assertEqual(self.st.pause_record()["by"], "js5 (self)")

    def test_the_agent_may_not_pause_itself_for_a_non_serious_reason(self):
        with self.assertRaises(PermissionError):
            self.st.pause(by="js5 (self)", now=fx.NOW, reason="not serious", serious=False)


class Retention(unittest.TestCase):
    """FIXTURE files with dates in their run folder names; 'today' is passed in."""

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="js5-ret-"))
        (self.root / "register.json").write_text(json.dumps(fx.REGISTER))
        self.files = {
            "old_raw": self.root / "runs/20261101-old-LIVE/A/collect/x/raw/greenhouse-oscar-attempt1.json",
            "old_out": self.root / "runs/20261101-old-LIVE/report.md",
            "new_raw": self.root / "runs/20261206-day3-LIVE/A/collect/x/raw/greenhouse-oscar-attempt1.json",
            "old_dec": self.root / "gate/archive/20260901/decisions.jsonl",
            "new_dec": self.root / "gate/decisions.jsonl",
        }
        for f in self.files.values():
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("FIXTURE file for the retention test\n")
        self.outside = pathlib.Path(tempfile.mkdtemp(prefix="js5-outside-")) / "keep.txt"
        self.outside.write_text("must never be touched")
        self.today = dt.date(2026, 12, 13)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)
        shutil.rmtree(self.outside.parent, ignore_errors=True)

    def test_dry_run_lists_and_deletes_nothing(self):
        plan = retention.plan(self.root, fx.REGISTER, self.today)
        listed = {pathlib.Path(p["path"]) for p in plan["delete"]}
        self.assertIn(self.files["old_raw"].relative_to(self.root), listed)
        self.assertIn(self.files["old_out"].relative_to(self.root), listed)
        self.assertNotIn(self.files["new_raw"].relative_to(self.root), listed)
        self.assertNotIn(self.files["new_dec"].relative_to(self.root), listed)
        self.assertTrue(all(f.exists() for f in self.files.values()))

    def test_apply_deletes_exactly_the_listed_files(self):
        plan = retention.plan(self.root, fx.REGISTER, self.today)
        retention.apply(self.root, plan)
        self.assertFalse(self.files["old_raw"].exists())
        self.assertFalse(self.files["old_out"].exists())
        self.assertTrue(self.files["new_raw"].exists())
        self.assertTrue(self.files["new_dec"].exists())
        self.assertTrue(self.outside.exists())
        self.assertEqual(retention.plan(self.root, fx.REGISTER, self.today)["delete"], [])

    def test_approval_records_follow_the_90_day_rule(self):
        plan = retention.plan(self.root, fx.REGISTER, self.today)
        listed = {pathlib.Path(p["path"]) for p in plan["delete"]}
        self.assertIn(self.files["old_dec"].relative_to(self.root), listed)  # 2026-09-01 is 103 days before

    def test_transcripts_are_listed_never_deleted(self):
        tdir = pathlib.Path(tempfile.mkdtemp(prefix="js5-transcripts-"))
        t = tdir / "session.jsonl"
        t.write_text("FIXTURE transcript")
        old = (dt.datetime(2026, 8, 1) - dt.datetime(1970, 1, 1)).total_seconds()
        os.utime(t, (old, old))
        plan = retention.plan(self.root, fx.REGISTER, self.today, transcripts_dir=tdir)
        self.assertEqual([p["path"] for p in plan["by_hand"]], [str(t)])
        retention.apply(self.root, plan)
        self.assertTrue(t.exists())
        shutil.rmtree(tdir, ignore_errors=True)


class Contest(unittest.TestCase):
    def test_a_contested_posting_holds_the_proposal(self):
        st = fx.make_state()
        p = fx.make_proposal(2)
        st.freeze(p)
        d = fx.make_decision(p)
        st.append_decision(d)
        key = p["items"][0]["key"]
        st.add_contest(key, what="FIXTURE: the employer says the pay is wrong", received_from="FIXTURE employer",
                       now=fx.NOW)
        self.assertEqual(gate.evaluate(p, d, fx.NOW, st).status, gate.DEFERRED)
        st.close_contest(key, by=fx.APPROVER, now=fx.NOW, outcome="FIXTURE: checked the posting; pay was right")
        self.assertEqual(gate.evaluate(p, d, fx.NOW, st).status, gate.APPROVED)


if __name__ == "__main__":
    unittest.main()
