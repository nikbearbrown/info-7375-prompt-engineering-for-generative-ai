"""Tests for the review findings of 2026-12-20 (review/JUDGMENTS.md), written before the fixes and failing first.

Written by Claude Code after the read-only review of 3345fb40. Each test names the finding it covers.

    python3 -m unittest tests.test_review_fixes -v
"""

import hashlib
import json
import unittest
from datetime import timedelta

from js5.common import ROOT
from tests.test_final import FinalWorld
from tests.test_gate import JOBS, T0


class Finding3TrailBindsWhatTheListSays(unittest.TestCase):
    def genuine_list(self):
        w = FinalWorld()
        w.decide("a", "r")
        run = w.run_record("2026-12-14T011000Z", T0 + timedelta(minutes=10), JOBS)
        self.assertTrue(w.final_apply(run)["passed"])
        return w, w.written()[0]

    def test_apply_logs_the_hash_of_the_list_it_wrote(self):
        w, listed = self.genuine_list()
        events = [json.loads(line) for line in (w.root / "state" / "gate-log.jsonl").read_text().splitlines()]
        applied = [e for e in events if e.get("event") == "apply" and e.get("passed")]
        self.assertEqual(len(applied), 1)
        self.assertEqual(applied[0].get("written_sha256"), hashlib.sha256(listed.read_bytes()).hexdigest())

    def test_the_trail_fails_a_list_whose_url_was_edited_after_a_genuine_apply(self):
        from final import trail
        w, listed = self.genuine_list()
        value = json.loads(listed.read_text())
        value["postings"][0]["url"] = "https://example.invalid/not-the-posting-she-approved"
        listed.write_text(json.dumps(value, indent=2) + "\n")
        result = trail.audit(w.root)[0]
        bad = [c["check"] for c in result["checks"] if not c["passed"]]
        self.assertFalse(result["passed"])
        self.assertIn("T4", bad, "the written posting no longer says what the proposal said")
        self.assertIn("T6", bad, "the list is not the file the passed apply wrote")

    def test_the_trail_still_passes_an_untouched_genuine_list(self):
        from final import trail
        w, _ = self.genuine_list()
        result = trail.audit(w.root)[0]
        self.assertTrue(result["passed"], result["checks"])


class Finding4TopSecretAlone(unittest.TestCase):
    def test_top_secret_without_active_or_clearance_is_flagged(self):
        from final import flags
        self.assertIsNotNone(flags.escalation("Requirements: Must hold Top Secret."))
        self.assertIsNotNone(flags.escalation("You must hold a current Top Secret, or be able to obtain one"))

    def test_an_optional_top_secret_is_still_not_flagged(self):
        from final import flags
        self.assertIsNone(flags.escalation("A Top Secret is a plus but not required."))


class Finding5H2CannotFailWithOneFit(unittest.TestCase):
    def row(self, label, approvable=True):
        return {"label": label, "skip_reason": None, "approvable": approvable, "approvable_with_v3": approvable}

    def test_h2_with_one_fit_is_marked_not_informative(self):
        from final.evaluate import lines
        h2 = lines([self.row("FIT"), self.row("SKIP")])["H2"]
        self.assertFalse(h2["informative"], "with 1 FIT, 'at most 1 lost' passes whatever happens")

    def test_h2_with_three_fit_is_informative(self):
        from final.evaluate import lines
        h2 = lines([self.row("FIT"), self.row("FIT"), self.row("FIT", approvable=False)])["H2"]
        self.assertTrue(h2["informative"])
        self.assertTrue(h2["passed"])


class Finding6SeededEvidenceSaysSo(unittest.TestCase):
    def test_every_kept_controlled_failure_sandbox_carries_a_seeded_marker(self):
        folders = sorted(p for p in (ROOT / "controlled-failure" / "evidence").iterdir() if p.is_dir())
        self.assertEqual(len(folders), 4)
        for folder in folders:
            for where in [folder] + ([folder / "approved"] if (folder / "approved").exists() else []):
                marker = where / "SEEDED.txt"
                self.assertTrue(marker.exists(), "%s has no SEEDED.txt" % where.relative_to(ROOT))
                self.assertIn("no person decided", marker.read_text(encoding="utf-8").lower())


if __name__ == "__main__":
    unittest.main()
