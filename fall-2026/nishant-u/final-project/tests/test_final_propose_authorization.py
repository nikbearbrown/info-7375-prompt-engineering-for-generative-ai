"""CONTRACT-FINAL.md item 2: a posting that says "must be authorized to work in the US without sponsorship"
is handled at propose time: skipped, with a note to ask a school international-student adviser (DSO), as
REGISTER.md's deferral case says. Written before the code.

CONSTRUCTED memory and run bodies in a temp root; no network.
"""
import json
import unittest

from tests.test_final_apply_recheck import (ASHBY_LIST, CREATED, GH_LIST, NOW, RUN_ID, TEXT, Base, cli, gh_job)

RESTRICTED = TEXT + "<p>Candidates must be authorized to work in the US without sponsorship.</p>"
BENEFIT = TEXT + "<p>We offer an employer-sponsored retirement plan.</p>"
DSO_WORDS = "ask a school international-student adviser (DSO)"


class Propose(Base):
    GH = {"faire": [gh_job(101, "Data Analyst"), gh_job(102, "Data Scientist", content=RESTRICTED),
                    gh_job(103, "Analytics Engineer", content=BENEFIT)],
          "instacart": [gh_job(201, "Data Analyst", "United States - Remote")]}

    def proposal_json(self):
        return json.loads(self.proposal.read_text(encoding="utf-8"))

    def test_the_restricted_posting_is_skipped_with_a_dso_note(self):
        p = self.proposal_json()
        keys = [e["key"] for e in p["entries"]]
        self.assertNotIn("greenhouse:faire:102", keys)
        skipped = p["authorization"]["skipped"]
        self.assertEqual([s["key"] for s in skipped], ["greenhouse:faire:102"])
        self.assertIn("must be authorized to work in the US without sponsorship", skipped[0]["wording"])
        self.assertIn(DSO_WORDS, skipped[0]["escalate"]["question"])
        self.assertEqual(skipped[0]["escalate"]["to"], "school international-student adviser (DSO)")

    def test_silent_and_benefit_sense_postings_stay(self):
        keys = [e["key"] for e in self.proposal_json()["entries"]]
        for k in ("greenhouse:faire:101", "greenhouse:faire:103", "greenhouse:instacart:201"):
            self.assertIn(k, keys)
        self.assertIn("greenhouse:faire:101", self.proposal_json()["authorization"]["checked"])

    def test_propose_prints_the_escalation(self):
        code, out, msg = cli(self.root, "propose", "--run-id", RUN_ID, "--created-at", "2099-01-01T12:30:00+00:00")
        self.assertEqual(code, 0, msg)
        self.assertEqual([e["key"] for e in out["escalations"]], ["greenhouse:faire:102"])
        self.assertIn(DSO_WORDS, out["escalations"][0]["question"])

    def test_apply_rebuilds_the_same_proposal_so_the_approval_still_counts(self):
        code, out, msg = self.apply()
        self.assertEqual(code, 0, (out, msg))
        self.assertTrue(self.approved_md().exists())


class NoSavedText(Base):
    def write_run_and_memory(self):
        super().write_run_and_memory()
        for body in (self.root / "runs" / RUN_ID).glob("W-*/raw/*.body"):
            body.unlink()                     # memory and metas only: no text to check

    def test_a_posting_without_saved_text_stays_and_is_listed_as_not_checked(self):
        p = json.loads(self.proposal.read_text(encoding="utf-8"))
        self.assertEqual(p["authorization"]["skipped"], [])
        self.assertEqual(sorted(p["authorization"]["not_checked"]), sorted(e["key"] for e in p["entries"]))


if __name__ == "__main__":
    unittest.main()
