"""Permissions (PLAN.md v2 "Permissions"; review #23)."""
import unittest

from tests.js4_helpers import ASHBY_LIST, GH_JOB, GH_LIST, RUN, mod, tmp


class Fetch(unittest.TestCase):
    def setUp(self):
        self.p = mod("policy").Policy(tmp(self), RUN)
        self.refused = mod("policy").PolicyRefused

    def test_only_the_listed_hosts_and_paths(self):
        for url in (GH_LIST.format(board="faire"), GH_LIST.format(board="instacart"),
                    GH_JOB.format(board="faire", id=8580854002), GH_JOB.format(board="instacart", id=7871825),
                    ASHBY_LIST):
            with self.subTest(url=url):
                self.p.authorize_fetch(url)

    def test_everything_else_is_refused(self):
        bad = ["https://example.com/v1/boards/faire/jobs",
               GH_LIST.format(board="stripe"),
               "http://boards-api.greenhouse.io/v1/boards/faire/jobs?content=true",
               "https://user@boards-api.greenhouse.io/v1/boards/faire/jobs?content=true",
               "https://boards-api.greenhouse.io/v1/boards/faire/jobs/123/../../stripe/jobs",
               "https://boards-api.greenhouse.io/v1/boards/faire/jobs/abc",
               GH_JOB.format(board="faire", id=1) + "?pay_transparency=true",  # matrix: not run
               "https://api.ashbyhq.com/posting-api/job-board/stripe",
               ASHBY_LIST + "?includeCompensation=true",
               "https://jobs.ashbyhq.com/poshmark"]
        for url in bad:
            with self.subTest(url=url), self.assertRaises(self.refused):
                self.p.authorize_fetch(url)

    def test_only_get(self):
        with self.assertRaises(self.refused):
            self.p.authorize_fetch(ASHBY_LIST, method="POST")

    def test_redirects_are_refused_even_to_an_allowed_url(self):
        for target in ("https://tracker.example.com/x", GH_LIST.format(board="faire")):
            with self.subTest(target=target), self.assertRaises(self.refused):
                self.p.on_redirect(302, target)


class Writes(unittest.TestCase):
    def setUp(self):
        self.root = tmp(self)
        self.p = mod("policy").Policy(self.root, RUN)
        self.refused = mod("policy").PolicyRefused

    def test_writes_inside_memory_notes_and_this_run(self):
        for rel in ("memory/memory.json", "notes/notes.jsonl", f"runs/{RUN}/raw/01-greenhouse-faire.body"):
            with self.subTest(rel=rel):
                path = self.p.authorize_write(rel)
                self.assertTrue(path.resolve().is_relative_to(self.root.resolve()))

    def test_writes_elsewhere_are_refused(self):
        for rel in ("runs/2026-11-10-1/report.json", "config/budgets.json", "PLAN.md",
                    "memory/../PLAN.md", f"runs/{RUN}/../../config/budgets.json",
                    str(self.root.parent / "outside.txt")):
            with self.subTest(rel=rel), self.assertRaises(self.refused):
                self.p.authorize_write(rel)


if __name__ == "__main__":
    unittest.main()
