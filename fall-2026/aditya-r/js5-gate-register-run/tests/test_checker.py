"""The independent checker: what makes it independent, and that it fails for the right reasons."""
import ast
import copy
import unittest
from pathlib import Path

from js5 import checker
from js5.canon import fingerprint
from tests import helpers as H

STDLIB = {"gzip", "hashlib", "html", "json", "re", "sys", "unicodedata", "html.parser", "pathlib"}


class TestIndependence(unittest.TestCase):
    def test_checker_imports_only_the_standard_library(self):
        tree = ast.parse(Path(checker.__file__).read_text())
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                self.assertEqual(n.level, 0, "no relative imports (they would reach js5)")
                mods.add(n.module)
        self.assertLessEqual(mods, STDLIB, mods - STDLIB)

    def test_checker_never_reads_label_or_plant(self):
        src = Path(checker.__file__).read_text()
        self.assertNotIn('["label"]', src)
        self.assertNotIn('"plant"', src)

    def test_own_fingerprint_agrees_with_generator(self):
        p, _ = H.proposal()
        self.assertEqual(checker.own_fingerprint(p), fingerprint(p))


class TestVerdicts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p, cls.blob = H.proposal()
        cls.rep = H.checked(cls.p, cls.blob)

    def test_production_passes_with_only_the_two_pay_whitespace_flags(self):
        self.assertEqual(self.rep["status"], "PASS_WITH_FLAGS")
        flags = [r for r in self.rep["results"] if r["verdict"] != "OK"]
        self.assertEqual([(r["item"], r["claim"]) for r in flags],
                         [("greenhouse:figma:6233043004", "pay"), ("greenhouse:figma:5551532004", "pay")])

    def test_planted_fully_remote_is_contradicted(self):
        p, blob = H.proposal(plant="naive-workplace")
        rep = H.checked(p, blob)
        self.assertEqual(rep["status"], "FAIL")
        bad = [r for r in rep["results"] if r["verdict"] == "CONTRADICTED"]
        self.assertIn("ashby:notion:85947779-6b87-466a-98bc-30a640448c28", [r["item"] for r in bad])
        self.assertTrue(all(r["claim"] == "workplace" for r in bad))

    def test_label_does_not_change_the_verdict(self):
        p = copy.deepcopy(self.p)
        p["label"] = "DELIBERATELY PLANTED RUN (controlled failure, plant: naive-workplace). Not for approval."
        self.assertEqual(H.checked(p, self.blob)["status"], "PASS_WITH_FLAGS")

    def test_edited_quote_fails(self):
        p = copy.deepcopy(self.p)
        lvl = next(c for c in p["covered"][0]["claims"] if c["field"] == "level")
        lvl["evidence"][0]["text"] = "0-1 years of software engineering experience"
        self.assertEqual(H.checked(p, self.blob)["status"], "FAIL")

    def test_edited_title_fails(self):
        p = copy.deepcopy(self.p)
        next(c for c in p["covered"][0]["claims"] if c["field"] == "title")["value"] = "AI Engineer, Early Career"
        self.assertEqual(H.checked(p, self.blob)["status"], "FAIL")

    def test_dropped_posting_breaks_the_partition(self):
        p = copy.deepcopy(self.p)
        p["needs_a_person"] = p["needs_a_person"][:1]
        rep = H.checked(p, self.blob)
        self.assertEqual(rep["status"], "FAIL")
        part = next(r for r in rep["results"] if r["claim"] == "partition of the postings in scope")
        self.assertEqual(part["verdict"], "FAIL")


if __name__ == "__main__":
    unittest.main()
