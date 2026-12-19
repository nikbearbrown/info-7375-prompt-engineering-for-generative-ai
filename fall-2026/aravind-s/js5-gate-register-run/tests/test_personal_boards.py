"""PERSONAL.md, The board list: the draft from a ranked list, and the approval bound to the list's fingerprint."""

import json
import unittest

from job_agent.errors import BrokenInput, Refused
from job_agent.personal import boards

from .personal_helpers import PrivateWorkspace

RANKED = """# A CONSTRUCTED ranked list

## 1. Programs (2)

| # | Fit | Company | Role | Location |
|---|---|---|---|---|
| 1 | 98 | **Example Co** | [SWE](https://jobs.ashbyhq.com/Example/0f0e0d0c-0b0a-4909-8807-060504030201) | NYC |
| 2 | 90 | **Other Labs** | [BE](https://job-boards.greenhouse.io/otherlabs/jobs/123) and [FE](https://boards.greenhouse.io/otherlabs/jobs/456) | SF |

## 2. Regular (3)

| # | Fit | Company | Role | Location |
|---|---|---|---|---|
| 3 | 80 | **Example Co** | [Platform](https://jobs.ashbyhq.com/example/11111111-2222-4333-8444-555555555555) | NYC |
| 4 | 70 | **Spaced AI** | [SWE](https://jobs.ashbyhq.com/Spaced%20AI/21111111-2222-4333-8444-555555555555) | SF |
| 5 | 60 | **Dotted** | [SWE](https://jobs.ashbyhq.com/dotted.ai/31111111-2222-4333-8444-555555555555) | SF |
| 6 | 60 | **Leverish** | [SWE](https://jobs.lever.co/leverish/41111111-2222-4333-8444-555555555555) | SF |
| 7 | 50 | **Workday Co** | [SWE](https://workdayco.wd5.myworkdayjobs.com/x/job/123) | SF |

## 4. Ruled out (1)

| # | Company | Role |
|---|---|---|
| 8 | **Blocked Co** | [SWE](https://jobs.ashbyhq.com/blockedco/51111111-2222-4333-8444-555555555555) |
"""


class DraftTest(unittest.TestCase):
    def test_the_draft_takes_the_ranked_sections_and_sets_aside_names_the_gate_refuses(self):
        draft = boards.draft_from_ranked(RANKED)
        self.assertEqual([(b["system"], b["name"], b["company"]) for b in draft["boards"]],
                         [("ashby", "example", "Example Co"), ("greenhouse", "otherlabs", "Other Labs"),
                          ("lever", "leverish", "Leverish")])
        self.assertEqual(draft["boards"][0]["name_in_link"], "Example")
        self.assertEqual(draft["boards"][0]["ranked_rows"], 2)
        self.assertEqual(sorted(s["name_in_link"] for s in draft["set_aside"]), ["Spaced%20AI", "dotted.ai"])
        self.assertIn("space", next(s for s in draft["set_aside"] if s["name_in_link"] == "Spaced%20AI")["why"])
        self.assertEqual(draft["by_system"], {"ashby": 1, "greenhouse": 1, "lever": 1})
        self.assertEqual(draft["rows_with_links"], 6)  # Workday rows are not read; section 4 is not read


class ApprovalTest(unittest.TestCase):
    def setUp(self):
        self.space = PrivateWorkspace()
        self.addCleanup(self.space.cleanup)
        self.path = self.space.private.boards

    def test_an_approved_list_loads_and_records_the_approval(self):
        data = boards.load(self.path)
        self.assertEqual(data["approval"]["by"], "test")
        self.assertEqual(data["approval"]["fingerprint"], boards.fingerprint(data["boards"]))

    def test_a_list_with_no_approval_is_refused(self):
        self.space.set_boards([("ashby", "example", "Example Co")], approve=False)
        with self.assertRaises(Refused) as caught:
            boards.load(self.path)
        self.assertIn("no approval", str(caught.exception))

    def test_a_board_added_after_the_approval_is_refused_until_approved_again(self):
        data = json.loads(self.path.read_text(encoding="utf-8"))
        data["boards"].append({"system": "lever", "name": "added", "company": "Added"})
        self.path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(Refused) as caught:
            boards.load(self.path)
        self.assertIn("changed since it was approved", str(caught.exception))
        boards.approve(self.space.private, by="test", words="yes, add it")
        self.assertEqual(len(boards.load(self.path)["boards"]), 2)

    def test_an_approval_needs_who_and_the_words(self):
        with self.assertRaises(Refused):
            boards.approve(self.space.private, by="", words="yes")
        with self.assertRaises(Refused):
            boards.approve(self.space.private, by="me", words=" ")

    def test_an_entry_with_a_url_or_a_bad_name_cannot_be_approved(self):
        for entry in ({"system": "ashby", "name": "x", "url": "https://evil.example/"},
                      {"system": "ashby", "name": "Bad Name"}):
            with self.subTest(entry=entry):
                self.path.write_text(json.dumps({"boards": [entry]}), encoding="utf-8")
                with self.assertRaises(BrokenInput):
                    boards.approve(self.space.private, by="me", words="yes")

    def test_a_draft_never_replaces_an_existing_list(self):
        with self.assertRaises(Refused):
            boards.write_draft(self.space.private, boards.draft_from_ranked(RANKED), source="ranked.md")
        self.path.unlink()
        target = boards.write_draft(self.space.private, boards.draft_from_ranked(RANKED), source="ranked.md")
        self.assertIsNone(json.loads(target.read_text(encoding="utf-8"))["approval"])
        with self.assertRaises(Refused):
            boards.load(target)


if __name__ == "__main__":
    unittest.main()
