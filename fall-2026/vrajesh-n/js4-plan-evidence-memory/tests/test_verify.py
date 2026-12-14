"""Direct tests of the independent checker on tiny hand-built inputs. Added after scripts/mutation_check.py showed that
nothing guarded the note-quote check (mutation M10)."""
import tempfile
import unittest
from pathlib import Path

from fixtures import gh_board, gh_job, make_root, write_raw
from earlybird import verify

D = "2026-12-05"
KEY = "greenhouse:acme"


class NoteQuotes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = make_root(self.tmp.name)
        write_raw(self.root, D, {"greenhouse_acme.json": gh_board([gh_job(1, text="We build tools. Entry level welcome.")])})
        self.summary = {"claims": [{"id": "c1", "kind": "board_count", "board": KEY, "posting": None, "value": 1,
                                    "label": None, "quote": "", "evidence": {"file": f"data/raw/{D}/greenhouse_acme.json"}}],
                        "text": [{"claim": "c1", "sentence": f"{KEY}: 1 postings in the listing"}]}

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, text, posting="1"):
        entry = {"id": "n1", "kind": "quote", "run": "r", "board": KEY, "posting": posting, "text": text}
        return verify.check(self.summary, {"boards": {}}, {"version": 1, "boards": {}}, self.root, 1, [entry], "r")

    def test_a_quote_that_occurs_in_the_posting_passes(self):
        self.assertEqual(self.check('title: "Software Engineer"')["result"], "PASS")
        self.assertEqual(self.check("...Entry level welcome...")["result"], "PASS")

    def test_a_quote_that_does_not_occur_fails(self):
        r = self.check('title: "Chief Wizard"')
        self.assertEqual(r["result"], "FAIL")
        self.assertTrue(any("quote not found" in d for d in r["discrepancies"]))

    def test_a_quote_about_a_posting_that_is_not_in_the_listing_fails(self):
        r = self.check('title: "Software Engineer"', posting="999")
        self.assertTrue(any("not in the raw listing" in d for d in r["discrepancies"]))

    def test_an_evidence_path_outside_the_project_is_refused_not_read(self):
        self.summary["claims"][0]["evidence"]["file"] = "../outside.json"
        r = verify.check(self.summary, {"boards": {}}, {"version": 1, "boards": {}}, self.root, 1, [], "r")
        self.assertEqual(r["result"], "FAIL")
        self.assertTrue(any("outside the project" in d for d in r["discrepancies"]))


if __name__ == "__main__":
    unittest.main()
