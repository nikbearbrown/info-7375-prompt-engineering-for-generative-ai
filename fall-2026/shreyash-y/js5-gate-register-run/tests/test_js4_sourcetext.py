"""The checks' own reading of the saved bytes (PLAN.md section 9, v2 F6). The producing route reads
postings through jsagent/posting.py and js3/; the checks must read them with code of their own and
still find every sentence the producer quotes. Written by Claude Code before js4/sourcetext.py."""
import ast
import json
import pathlib
import re
import unittest

from jsagent import posting, providers
from js3 import filtering

HERE = pathlib.Path(__file__).resolve().parent.parent
RAW = HERE / "runs" / "20261125T220655Z" / "raw"
PAY = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?\s*[kK]?\s*(?:[-–—]|to)\s*\$?\s?\d")


class Decoding(unittest.TestCase):
    def setUp(self):
        from js4 import sourcetext
        self.st = sourcetext

    def test_every_greenhouse_pay_sentence_the_producer_quotes_is_found_by_the_checks(self):
        for board in ("oscar", "klaviyo"):
            raw = (RAW / f"greenhouse-{board}-attempt1.json").read_bytes()
            missing, n = [], 0
            for job in json.loads(raw)["jobs"]:
                text = posting.content_text(job.get("content"))
                m = PAY.search(text)
                if not m:
                    continue
                n += 1
                sentence = filtering.sentence_with(text, m.start(), m.end())
                found = self.st.find("greenhouse", raw, str(job["id"]))
                if not self.st.contains(self.st.text("greenhouse", found), sentence):
                    missing.append(job["id"])
            self.assertGreater(n, 100)
            self.assertEqual(missing, [], f"{board}: {len(missing)} of {n} pay sentences not found")

    def test_lever_and_ashby_text_hold_what_the_producer_reads(self):
        for ats, token, name in (("lever", "palantir", "lever-palantir-attempt1.json"),
                                 ("ashby", "linear", "ashby-linear-attempt1.json")):
            raw = (RAW / name).read_bytes()
            postings, _ = providers.parse(ats, token, 200, raw)
            for p in postings[:40]:
                job = self.st.find(ats, raw, p["id"])
                self.assertIsNotNone(job)
                words = p["content"].split()
                probe = " ".join(words[len(words) // 2: len(words) // 2 + 12])
                self.assertTrue(self.st.contains(self.st.text(ats, job), probe), (ats, p["id"], probe))

    def test_a_posting_that_is_not_in_the_bytes_is_none(self):
        raw = (RAW / "greenhouse-oscar-attempt1.json").read_bytes()
        self.assertIsNone(self.st.find("greenhouse", raw, "999999999999"))

    def test_fields_and_the_boards_own_dates(self):
        raw = (RAW / "lever-palantir-attempt1.json").read_bytes()
        job = json.loads(raw)[0]
        f = self.st.fields("lever", job)
        self.assertEqual(f["workplace"], "hybrid")
        self.assertTrue(f["dates"]["createdAt"].startswith("2026-"))
        raw = (RAW / "ashby-linear-attempt1.json").read_bytes()
        f = self.st.fields("ashby", json.loads(raw)["jobs"][0])
        self.assertIs(f["is_remote"], True)
        self.assertIn("publishedAt", f["dates"])
        raw = (RAW / "greenhouse-oscar-attempt1.json").read_bytes()
        f = self.st.fields("greenhouse", json.loads(raw)["jobs"][0])
        self.assertIn("first_published", f["dates"])

    def test_the_module_imports_nothing_from_the_producing_code(self):
        tree = ast.parse((HERE / "js4" / "sourcetext.py").read_text())
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                names.add((node.module or "").split(".")[0])
        self.assertEqual(names - {"html", "json", "re", "datetime", "unicodedata"}, set(), names)


if __name__ == "__main__":
    unittest.main()
