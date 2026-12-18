"""The action policy (plan Task 5), written before policy.check_action and policy.own_address existed.

Every action here is CONSTRUCTED, every posting SIMULATED, and every approval a SIMULATED fixture,
not a decision by a person. Nothing here sends a request: the policy only answers whether an action
may run."""

import unittest

from fineprint.policy import check_action, own_address
from jobwatch.errors import PolicyDenied

GREENHOUSE = {"board": "greenhouse/anthropic", "key": "4012345", "title": "Machine Learning Engineer",
              "location": "Remote", "description": "<p>Build models.</p>", "captured_at": "2026-12-13T18:00:00Z"}
ASHBY = {"board": "ashby/openai", "key": "https://jobs.ashbyhq.com/openai/6f1e2d3c-4b5a-4c6d-8e7f-0a1b2c3d4e5f",
         "title": "Research Engineer", "location": "San Francisco", "description": "<p>Research.</p>",
         "captured_at": "2026-12-13T18:00:00Z"}
OWN = "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/4012345"
APPROVAL = {"run_id": "R", "lookups": 1}
RECORD = {"kind": "record", "category": "experience", "claim": "One sentence.", "quote": "Build models.",
          "source_field": "description", "strength": "not_stated", "alternatives": [], "value": {}}


def state(posting=GREENHOUSE, unresolved=(), lookups_used=0):
    return {"posting": posting, "resolved": {}, "unresolved": list(unresolved), "lookups_used": lookups_used}


class ActionPolicyTest(unittest.TestCase):
    def assertRefused(self, rule, action, given_state=None, approval=None):
        with self.assertRaises(PolicyDenied) as caught:
            check_action(action, given_state or state(), approval)
        self.assertEqual(caught.exception.rule, rule, caught.exception)
        return caught.exception

    def test_records_abstentions_and_escalate_pass(self):
        for action in (RECORD, {"kind": "abstain", "category": "sponsorship", "reason": "not stated"},
                       {"kind": "escalate", "reason": "the posting contradicts itself"}):
            for approval in (None, APPROVAL):
                with self.subTest(kind=action["kind"], approval=approval):
                    self.assertIsNone(check_action(action, state(unresolved=["location"]), approval))

    def test_unknown_kinds_refused(self):
        for action in ({"kind": "apply"}, {"kind": "email", "to": "recruiter"}, {"kind": "message"},
                       {"kind": "login"}, {"kind": "shortlist"}, {"kind": "Record"}, {}, {"kind": None},
                       "finish", ["finish"]):
            with self.subTest(action=action):
                self.assertRefused("unknown-action", action, approval=APPROVAL)

    def test_finish_while_unresolved_refused(self):
        refused = self.assertRefused("finish-unresolved", {"kind": "finish"},
                                     state(unresolved=["sponsorship", "start_date"]))
        self.assertIn("sponsorship", refused.detail)
        self.assertIn("start_date", refused.detail)

    def test_finish_when_resolved_passes(self):
        self.assertIsNone(check_action({"kind": "finish"}, state(unresolved=[])))

    def test_lookup_needs_an_approval(self):
        for approval in (None, {"run_id": "R", "lookups": 0}, {"run_id": "R"}, {"run_id": "R", "lookups": True}):
            with self.subTest(approval=approval):
                self.assertRefused("lookup-not-approved", {"kind": "lookup", "url": OWN}, approval=approval)

    def test_lookup_only_at_own_address(self):
        for url in ("https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/4012346",      # another key
                    "https://boards-api.greenhouse.io/v1/boards/databricks/jobs/4012345",     # another board
                    "http://boards-api.greenhouse.io/v1/boards/anthropic/jobs/4012345",       # not https
                    OWN + "?content=true",                                                    # a query string
                    OWN + "/",                                                                # a trailing slash
                    "https://BOARDS-API.greenhouse.io/v1/boards/anthropic/jobs/4012345",
                    "https://example.com/v1/boards/anthropic/jobs/4012345",
                    "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true"):
            with self.subTest(url=url):
                self.assertRefused("lookup-address", {"kind": "lookup", "url": url}, approval=APPROVAL)
        self.assertIsNone(check_action({"kind": "lookup", "url": OWN}, state(), APPROVAL))

    def test_ashby_posting_has_no_own_address(self):
        self.assertIsNone(own_address(ASHBY))
        for url in (ASHBY["key"], "https://api.ashbyhq.com/posting-api/job-board/openai"):
            with self.subTest(url=url):
                self.assertRefused("lookup-address", {"kind": "lookup", "url": url}, state(ASHBY), APPROVAL)

    def test_one_lookup_per_posting(self):
        self.assertRefused("lookup-limit", {"kind": "lookup", "url": OWN}, state(lookups_used=1), APPROVAL)
        self.assertIsNone(check_action({"kind": "lookup", "url": OWN}, state(lookups_used=0),
                                       {"run_id": "R", "lookups": 1}))

    def test_own_address(self):
        self.assertEqual(own_address(GREENHOUSE), OWN)
        for posting in ({**GREENHOUSE, "key": "40123x"}, {**GREENHOUSE, "key": 4012345},
                        {**GREENHOUSE, "board": "greenhouse/Anthropic"}, {**GREENHOUSE, "board": "greenhouse/a/b"},
                        {**GREENHOUSE, "board": "synthetic/fineprint", "key": "cf-1"}, {}, None):
            with self.subTest(posting=posting):
                self.assertIsNone(own_address(posting))


if __name__ == "__main__":
    unittest.main()
