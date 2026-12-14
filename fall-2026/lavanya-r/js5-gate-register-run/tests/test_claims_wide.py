"""demos/claims_wide.py with fakes only (no Claude, no network): the budget
refusal, worker-A-kept selection, and the wide checker's verdict counts."""

import importlib.util
import pathlib
import unittest

HERE = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "claims_wide", HERE / "demos" / "claims_wide.py")
cw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cw)

TEXT = ("Build ML systems in Python. Pay: $120,000 - $150,000 per year. "
        "We sponsor visas for this role. ") * 3
P = {"key": "ashby/acme/1", "ats": "ashby", "locations": ["Boston, MA"],
     "text": TEXT, "is_remote": False}


def claim(field, value, quote="", status="ok"):
    return {"key": "ashby/acme/1", "field": field, "value": value,
            "quote": quote, "status": status}


class TestClaimsWide(unittest.TestCase):
    def test_budget_refuses_when_calls_would_exceed_limit(self):
        self.assertEqual(cw.budget_check(18, 4, 40), 22)
        self.assertEqual(cw.budget_check(36, 4, 40), 40)       # boundary
        with self.assertRaises(cw.BudgetRefused):
            cw.budget_check(37, 4, 40)

    def test_kept_keys_are_only_worker_a_keeps_of_this_run_by_score(self):
        notes = {"notes": {
            "a/b/1": {"A": [{"run": "r", "verdict": "keep",
                             "source": {"score": 5}}]},
            "a/b/2": {"A": [{"run": "r", "verdict": "keep",
                             "source": {"score": 7}}]},
            "a/b/3": {"A": [{"run": "r", "verdict": "reject",
                             "source": {"score": 9}}]},
            "a/b/4": {"A": [{"run": "old", "verdict": "keep",
                             "source": {"score": 9}}]}}}
        self.assertEqual(cw.kept_keys(notes, "r"), ["a/b/2", "a/b/1"])

    def test_checker_counts_checked_withdrawn_unchecked(self):
        found = [claim("location", "Boston, MA"),               # checked
                 claim("location", "Austin, Texas"),            # withdrawn
                 claim("remote", "not_stated"),                 # withdrawn
                 claim("remote", "hybrid"),                     # unchecked
                 claim("pay", None, status="INVALID")]          # withdrawn
        raws = {"ashby/acme/1": {"workplaceType": "OnSite"}}
        res, t = cw.check_claims(found[:3] + found[4:],
                                 {"ashby/acme/1": P}, raws)
        self.assertEqual((t["claims"], t["postings"], t["checked"],
                          t["withdrawn"], t["unchecked"]), (4, 1, 1, 3, 0))
        _, t2 = cw.check_claims([found[3]], {"ashby/acme/1": P}, {})
        self.assertEqual(t2["unchecked"], 1)


if __name__ == "__main__":
    unittest.main()
