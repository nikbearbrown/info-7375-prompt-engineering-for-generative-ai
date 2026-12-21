"""Allow-list amendment 2026-12-17 (PLAN.md "Permissions"; Nishant U's decision of the same day).

greenhouse:stitchfix and greenhouse:renttherunway are allowed for the held-out transfer test only: the
list endpoint (?content=true) and the per-job endpoint, GET only, under the same budgets. A Policy built
for any other purpose (the default) still refuses them. Every other board stays refused in both modes.
Written before the policy change; see the commit message for the pre-change run.
"""
import unittest

from tests.js4_helpers import ASHBY_LIST, GH_JOB, GH_LIST, RUN, mod, tmp

NEW = ("stitchfix", "renttherunway")
TRANSFER = "heldout-transfer"


def new_board_urls():
    for board in NEW:
        yield GH_LIST.format(board=board)
        yield GH_JOB.format(board=board, id=7654321)


OTHERS = [
    GH_LIST.format(board="etsy"), GH_LIST.format(board="warbyparker"), GH_LIST.format(board="gopuff"),
    GH_LIST.format(board="stripe"), GH_JOB.format(board="etsy", id=123),
    GH_LIST.format(board="stitchfixx"), GH_LIST.format(board="renttherunway2"),
    GH_LIST.format(board="StitchFix"),
    "https://api.ashbyhq.com/posting-api/job-board/whatnot",
    "https://api.ashbyhq.com/posting-api/job-board/stitchfix",
    "https://boards-api.greenhouse.io/v1/boards/stitchfix/jobs/123/../../etsy/jobs",
    "https://boards-api.greenhouse.io/v1/boards/stitchfix/jobs/abc",
    "https://boards-api.greenhouse.io/v1/boards/stitchfix/jobs",                    # no content=true
    GH_JOB.format(board="stitchfix", id=1) + "?pay_transparency=true",
    "http://boards-api.greenhouse.io/v1/boards/stitchfix/jobs?content=true",
    "https://boards-api.greenhouse.io.evil.example/v1/boards/stitchfix/jobs?content=true",
    "https://user@boards-api.greenhouse.io/v1/boards/stitchfix/jobs?content=true",
    "https://boards.greenhouse.io/stitchfix",
]


class DefaultPolicy(unittest.TestCase):
    def setUp(self):
        self.p = mod("policy").Policy(tmp(self), RUN)
        self.refused = mod("policy").PolicyRefused

    def test_the_new_boards_are_still_refused_outside_the_transfer_test(self):
        for url in new_board_urls():
            with self.subTest(url=url), self.assertRaises(self.refused):
                self.p.authorize_fetch(url)

    def test_other_boards_are_still_refused(self):
        for url in OTHERS:
            with self.subTest(url=url), self.assertRaises(self.refused):
                self.p.authorize_fetch(url)

    def test_the_three_original_boards_are_unchanged(self):
        for url in (GH_LIST.format(board="faire"), GH_JOB.format(board="instacart", id=7871825), ASHBY_LIST):
            with self.subTest(url=url):
                self.p.authorize_fetch(url)


class TransferPolicy(unittest.TestCase):
    def setUp(self):
        self.policy = mod("policy")
        self.p = self.policy.Policy(tmp(self), RUN, purpose=TRANSFER)

    def test_the_new_boards_list_and_per_job_endpoints_are_allowed(self):
        for url in new_board_urls():
            with self.subTest(url=url):
                self.assertEqual(self.p.authorize_fetch(url), "boards-api.greenhouse.io")

    def test_other_boards_are_still_refused(self):
        for url in OTHERS:
            with self.subTest(url=url), self.assertRaises(self.policy.PolicyRefused):
                self.p.authorize_fetch(url)

    def test_get_only_and_no_redirects(self):
        for url in new_board_urls():
            for method in ("POST", "PUT", "DELETE", "HEAD"):
                with self.subTest(url=url, method=method), self.assertRaises(self.policy.PolicyRefused):
                    self.p.authorize_fetch(url, method=method)
        with self.assertRaises(self.policy.PolicyRefused):
            self.p.on_redirect(302, GH_LIST.format(board="stitchfix"))

    def test_the_three_original_boards_are_unchanged(self):
        for url in (GH_LIST.format(board="faire"), GH_JOB.format(board="instacart", id=7871825), ASHBY_LIST):
            with self.subTest(url=url):
                self.p.authorize_fetch(url)

    def test_an_unknown_purpose_is_refused(self):
        for purpose in ("transfer", "HELDOUT-TRANSFER", "anything"):
            with self.subTest(purpose=purpose), self.assertRaises(self.policy.PolicyRefused):
                self.policy.Policy(tmp(self), RUN, purpose=purpose)


class Recorded(unittest.TestCase):
    def test_plan_md_records_the_dated_amendment_naming_both_boards(self):
        from pathlib import Path
        plan = (Path(__file__).resolve().parents[1] / "PLAN.md").read_text(encoding="utf-8")
        lines = [l for l in plan.splitlines() if l.startswith("- Amendment 2026-12-17")]
        self.assertEqual(len(lines), 1)
        for board in NEW:
            self.assertIn(board, lines[0])
        self.assertIn("held-out transfer test only", lines[0])


if __name__ == "__main__":
    unittest.main()
