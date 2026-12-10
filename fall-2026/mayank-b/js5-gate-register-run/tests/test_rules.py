"""Per-posting rules (APPROVAL.md §5), on small hand-written postings. No network."""
from __future__ import annotations

import json
import unittest

from tests.helpers import ROOT  # noqa: F401  (sets sys.path)

from js5 import policy, rules  # noqa: E402

CFG = {k: json.loads((ROOT / f"config/{f}").read_text()) for k, f in
       (("filter", "filter.json"), ("claim_rules", "claim-rules.json"), ("skip_rules", "skip-rules.json"))}
BODY = " We use Python, SQL, LLM evaluation and agents every day. "
ANTHROPIC_VISA = " We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every candidate. "


def post(title="ML Engineer", location="Boston, MA", text=BODY):
    return {"board": "greenhouse/x", "id": "1", "title": title, "location": location, "url": "", "updated": None, "text": text}


def gh(lt="On-Site"):
    return {"metadata": [{"name": "Location Type", "value": lt}]}


def decide(p, raw=None, status="live", ats="greenhouse"):
    return rules.decide(p, raw if raw is not None else gh(), ats, status, CFG)


class RuleTests(unittest.TestCase):
    def test_dead_skips_first(self):
        self.assertEqual(decide(post(), status="dead")["rule"], "1-dead")

    def test_filter_reject_skips(self):
        self.assertEqual(decide(post(location="Bangalore, India"))["rule"], "2-filter")
        self.assertEqual(decide(post(title="Senior ML Engineer"))["rule"], "2-filter")

    def test_topic_only_needs_engineer_or_scientist(self):
        self.assertEqual(decide(post(title="Controls Specialist, Security GRC"))["rule"], "3-topic-only")
        self.assertEqual(decide(post(title="Research Engineer, Post-Training"))["rule"], "8-keep")
        self.assertEqual(decide(post(title="Research Scientist/Engineer, Biological Safety"))["rule"], "8-keep")
        self.assertEqual(decide(post(title="Applied Scientist, Engineering"))["rule"], "8-keep")
        # 'Engineering' is not the word 'Engineer'
        self.assertEqual(decide(post(title="Developer Relations, Engineering"))["rule"], "3-topic-only")

    def test_role_word_keep_not_affected_by_rule3(self):
        self.assertEqual(decide(post(title="Applied AI Architect"))["rule"], "8-keep")

    def test_non_engineering_prefix(self):
        self.assertEqual(decide(post(title="Recruiter, Applied AI"))["rule"], "4-not-engineering")
        self.assertEqual(decide(post(title="Sales Engineer, LLM"))["rule"], "4-not-engineering")
        # a prefix must be a whole word: 'Salesforce' is not 'Sales'
        self.assertNotEqual(decide(post(title="Salesforce ML Engineer"))["rule"], "4-not-engineering")

    def test_sponsorship(self):
        self.assertEqual(decide(post(text=BODY + "Not currently able to sponsor visas for fellows."))["rule"], "5-no-sponsorship")
        self.assertEqual(decide(post(text=BODY + "Authorization to work without employer sponsorship is required."))["rule"], "5-no-sponsorship")
        self.assertEqual(decide(post(text=BODY + "Visa sponsorship is available for this role."))["rule"], "5-sponsorship-unverified")
        self.assertEqual(decide(post(text=BODY + "Visa sponsorship is available. We do not sponsor visas."))["rule"], "5-sponsorship-mixed")
        r = decide(post(text=BODY + ANTHROPIC_VISA))
        self.assertEqual((r["rule"], r["sponsorship"]), ("8-keep", "case-by-case"))
        self.assertEqual(decide(post())["sponsorship"], "none")

    @unittest.expectedFailure
    def test_h1b_wording_KNOWN_GAP(self):
        """KNOWN GAP inherited from JS4 (found 2026-12-10 by this file's first run): textnorm.norm() rewrites
        'H-1B' as 'h - 1b', so no claim-rules pattern containing 'h-1b' can ever match. 0 of the 2026-11-30
        postings mention H-1B, so no recorded result changed. Not fixed: the claim rules are JS4's, copied
        unchanged (APPROVAL.md §5); fixing them is Mayank's decision (notes/PROGRESS.md)."""
        self.assertEqual(decide(post(text=BODY + "We do not sponsor H-1B visas."))["rule"], "5-no-sponsorship")

    def test_executive_sponsors_is_not_visa(self):
        self.assertEqual(decide(post(text=BODY + "You will work with executive sponsors."))["sponsorship"], "none")

    def test_work_authorization_escalates(self):
        for s in ("Must be a U.S. citizen.", "Requires an active security clearance.", "Subject to export control rules.",
                  "Candidates on STEM OPT are welcome.", "OPT candidates should apply."):
            self.assertEqual(decide(post(text=BODY + s))["rule"], "6-work-authorization", s)
        self.assertEqual(decide(post(text=BODY + "You can opt out of marketing emails."))["rule"], "8-keep")

    def test_remote_conflict_only_when_location_rests_on_remote(self):
        remote_loc = "London, UK; Remote-Friendly, United States"
        self.assertEqual(decide(post(location=remote_loc), gh("On-Site"))["rule"], "7-remote-conflict")
        self.assertEqual(decide(post(location=remote_loc), gh("Remote"))["rule"], "8-keep")
        self.assertEqual(decide(post(location="San Francisco, CA"), gh("On-Site"))["rule"], "8-keep")

    def test_first_rule_decides(self):
        r = decide(post(title="Recruiter, Applied AI", text=BODY + "Visa sponsorship is available."), status="dead")
        self.assertEqual(r["rule"], "1-dead")


class PolicyTests(unittest.TestCase):
    def test_allow_list(self):
        policy.check_url("https://boards-api.greenhouse.io/v1/boards/x/jobs")
        for bad in ("http://boards-api.greenhouse.io/x", "https://evil.boards-api.greenhouse.io.example/x",
                    "https://boards-api.greenhouse.io.evil.com/x", "https://www.linkedin.com/jobs"):
            with self.assertRaises(policy.PolicyError):
                policy.check_url(bad)
        with self.assertRaises(policy.PolicyError):
            policy.check_url("https://api.ashbyhq.com/x", "POST")

    def test_write_roots(self):
        policy.write_path(ROOT, "shortlist/approved-2026-12-10.json")
        for bad in ("APPROVAL.md", "config/skip-rules.json", "../js4-plan-evidence-memory/state/memory.json", "shortlist"):
            with self.assertRaises(policy.PolicyError):
                policy.write_path(ROOT, bad)


if __name__ == "__main__":
    unittest.main()
