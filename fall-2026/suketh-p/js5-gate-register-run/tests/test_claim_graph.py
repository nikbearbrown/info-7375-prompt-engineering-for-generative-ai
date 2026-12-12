"""checks/claim_graph.py: every claim in REPORT.md traced to the records that support it.

claims/graph.json lists each claim with its records: a saved file, its SHA-256, and either a
field to recompute a value from (JSON, gzipped or not) or a phrase the file must contain. The
check runs the way a TA would run it (python3 -I, a separate process, from the folder that
holds claims/) on records built in a temporary folder, so these tests test the check, not any
real report."""

import gzip
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECKER = Path(__file__).resolve().parent.parent / "checks" / "claim_graph.py"


class ClaimGraphTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "runs" / "R" / "raw").mkdir(parents=True)
        (self.root / "claims").mkdir()
        self.save("runs/R/trace.json", json.dumps({"status": "incomplete",
                                                   "events": [{"board": "a", "count": 3},
                                                              {"board": "b", "count": 1551}]}).encode())
        self.save("runs/R/raw/a.body.gz", gzip.compress(json.dumps({"jobs": [{}, {}, {}]}).encode(), mtime=0))
        self.save("APPROVALS.md", "The student's reply:\n\n> Approved\n".encode())
        self.report("The download saved 3 postings from board a.")

    def save(self, relative, data):
        (self.root / relative).write_bytes(data)

    def sha(self, relative):
        return hashlib.sha256((self.root / relative).read_bytes()).hexdigest()

    def report(self, text):
        (self.root / "REPORT.md").write_text(f"# Report\n\n{text}\n", encoding="utf-8")

    def record(self, relative="runs/R/trace.json", field=("events", 0, "count"), value=3, **extra):
        entry = {"path": relative, "sha256": self.sha(relative)}
        if field is not None:
            entry.update(field=list(field), value=value)
        entry.update(extra)
        return entry

    def graph(self, *claims):
        (self.root / "claims" / "graph.json").write_text(
            json.dumps({"report": "REPORT.md", "claims": list(claims)}), encoding="utf-8")

    def run_checker(self, *args):
        done = subprocess.run([sys.executable, "-I", str(CHECKER), *args], cwd=self.root,
                              capture_output=True, text=True)
        return done.returncode, done.stdout, done.stderr

    def check(self, *extra):
        return self.run_checker("claims/graph.json", *extra)

    def test_a_claim_whose_record_gives_its_number_is_supported(self):
        self.graph({"id": "C1", "claim": "The download saved 3 postings from board a.",
                    "records": [self.record()]})
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("SUPPORTED C1", out)

    def test_a_claim_with_no_records_is_unsupported(self):
        self.graph({"id": "C1", "claim": "The download saved 3 postings from board a.", "records": []})
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("UNSUPPORTED C1", out)

    def test_a_changed_file_breaks_the_claim(self):
        entry = self.record()
        self.save("runs/R/trace.json", b'{"events": [{"board": "a", "count": 3}]}')
        self.graph({"id": "C1", "claim": "The download saved 3 postings from board a.", "records": [entry]})
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("BROKEN C1: runs/R/trace.json: sha256 differs", out)

    def test_a_missing_file_breaks_the_claim(self):
        entry = self.record()
        (self.root / "runs" / "R" / "trace.json").unlink()
        self.graph({"id": "C1", "claim": "The download saved 3 postings from board a.", "records": [entry]})
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("BROKEN C1: runs/R/trace.json: missing", out)

    def test_a_field_the_record_lacks_breaks_the_claim(self):
        # an index past the end, a key that is not there, a step into a number
        for field in (("events", 5, "count"), ("events", 0, "total"), ("events", 0, "count", "x")):
            with self.subTest(field=field):
                self.graph({"id": "C1", "claim": "The download saved 3 postings from board a.",
                            "records": [self.record(field=field)]})
                code, out, _ = self.check()
                self.assertEqual(code, 1, out)
                self.assertIn(f"BROKEN C1: runs/R/trace.json: no field {'/'.join(map(str, field))}", out)

    def test_a_recomputed_number_that_differs_from_the_graph_is_a_mismatch(self):
        self.graph({"id": "C1", "claim": "The download saved 3 postings from board a.",
                    "records": [self.record(value=4)]})
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("MISMATCH C1: runs/R/trace.json events/0/count is 3, the graph says 4", out)

    def test_a_number_the_claim_does_not_state_is_a_mismatch(self):
        self.report("The download saved 30 postings from board a.")
        self.graph({"id": "C1", "claim": "The download saved 30 postings from board a.",
                    "records": [self.record()]})
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("MISMATCH C1: the claim does not state 3", out)

    def test_a_number_written_with_thousands_commas_matches(self):
        self.report("Board b listed 1,551 postings.")
        self.graph({"id": "C1", "claim": "Board b listed 1,551 postings.",
                    "records": [self.record(field=("events", 1, "count"), value=1551)]})
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)

    def test_a_digit_inside_a_name_does_not_state_a_number(self):
        self.report("JS3 saved 30 postings from board a.")
        self.graph({"id": "C1", "claim": "JS3 saved 30 postings from board a.", "records": [self.record()]})
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("MISMATCH C1: the claim does not state 3", out)

    def test_a_decimal_is_read_whole(self):
        self.save("runs/R/score.json", b'{"precision": 0.83}')
        self.report("Precision was 0.83. The download saved 3.5 postings from board a.")
        self.graph({"id": "C1", "claim": "Precision was 0.83.",
                    "records": [self.record("runs/R/score.json", field=("precision",), value=0.83)]},
                   {"id": "C2", "claim": "The download saved 3.5 postings from board a.",
                    "records": [self.record()]})
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("SUPPORTED C1: Precision was 0.83.", out)
        self.assertIn("MISMATCH C2: the claim does not state 3", out)

    def test_a_word_value_must_be_stated_in_the_claim(self):
        self.report("The run ended incomplete, by design.")
        self.graph({"id": "C1", "claim": "The run ended incomplete, by design.",
                    "records": [self.record(field=("status",), value="incomplete")]})
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)
        self.report("The run ended complete, by design.")
        self.graph({"id": "C1", "claim": "The run ended complete, by design.",
                    "records": [self.record(field=("status",), value="incomplete")]})
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("MISMATCH C1: the claim does not state incomplete", out)

    def test_a_word_is_stated_only_as_a_whole_word(self):
        self.save("runs/R/other.json", b'{"status": "complete"}')
        for value, relative, claim in (("complete", "runs/R/other.json", "The run ended incomplete, by design."),
                                       ("incomplete", "runs/R/trace.json", "The run's incompleteness was by design.")):
            with self.subTest(value=value, claim=claim):
                self.report(claim)
                self.graph({"id": "C1", "claim": claim,
                            "records": [self.record(relative, field=("status",), value=value)]})
                code, out, _ = self.check()
                self.assertEqual(code, 1, out)
                self.assertIn(f"MISMATCH C1: the claim does not state {value}", out)

    def test_a_count_is_recomputed_from_a_gzipped_raw_body(self):
        self.graph({"id": "C1", "claim": "The download saved 3 postings from board a.",
                    "records": [self.record("runs/R/raw/a.body.gz", field=("jobs",), value=3,
                                            measure="length")]})
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)

    def test_a_text_record_supports_a_claim_by_containing_a_phrase(self):
        self.report("The student approved R1.")
        self.graph({"id": "C1", "claim": "The student approved R1.",
                    "records": [self.record("APPROVALS.md", field=None, contains="> Approved")]})
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)

    def test_a_phrase_the_text_record_lacks_is_a_mismatch(self):
        self.report("The student approved R1.")
        self.graph({"id": "C1", "claim": "The student approved R1.",
                    "records": [self.record("APPROVALS.md", field=None, contains="> Refused")]})
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("MISMATCH C1: APPROVALS.md does not contain '> Refused'", out)

    def test_line_breaks_in_the_report_and_in_a_text_record_do_not_matter(self):
        (self.root / "REPORT.md").write_text("# Report\n\nThe download saved 3\npostings from board a.\n",
                                             encoding="utf-8")
        self.save("NOTES.md", b"The student\napproved R1.\n")
        self.graph({"id": "C1", "claim": "The download saved 3 postings from board a.",
                    "records": [self.record(), self.record("NOTES.md", field=None, contains="student approved")]})
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)

    def test_a_claim_that_is_not_in_the_report_is_flagged(self):
        self.graph({"id": "C1", "claim": "The download saved 3 postings from board b.",
                    "records": [self.record()]})
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("NOT IN REPORT C1", out)

    def test_the_last_line_counts_claims_not_problems(self):
        self.graph({"id": "C1", "claim": "The download saved 3 postings from board a.", "records": [self.record()]},
                   {"id": "C2", "claim": "The download saved 3 postings from board b.",
                    "records": [self.record(value=4)]})
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertEqual(out.splitlines()[-1], "claims: 1 supported, 1 not supported")

    def test_mermaid_draws_each_claim_and_its_records(self):
        self.save("NOTES.md", b'The student wrote "Approved".\n')
        self.graph({"id": "C1", "claim": "The download saved 3 postings from board a.",
                    "records": [self.record(),
                                self.record("runs/R/raw/a.body.gz", field=("jobs",), value=3,
                                            measure="length")]},
                   {"id": "C2", "claim": 'The student said "Approved".',
                    "records": [self.record("APPROVALS.md", field=None, contains="> Approved"),
                                self.record("NOTES.md", field=None, contains='"Approved"')]},
                   {"id": "C3", "claim": "The download saved 3 postings from board a.", "records": []})
        code, out, _ = self.check("--mermaid")
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("flowchart LR"), out)
        self.assertIn('C1 --> C1R1["runs/R/trace.json<br>events/0/count = 3"]', out)
        self.assertIn('C1 --> C1R2["runs/R/raw/a.body.gz<br>jobs (count) = 3"]', out)
        self.assertIn('C2["C2: The student said #quot;Approved#quot;."]', out)
        self.assertIn('C2 --> C2R1["APPROVALS.md<br>contains > Approved"]', out)
        self.assertIn('C2 --> C2R2["NOTES.md<br>contains #quot;Approved#quot;"]', out)
        self.assertIn("class C3 unsupported", out)
        self.assertIn("classDef unsupported stroke-dasharray: 5 5", out)

    def test_a_graph_file_that_does_not_exist_is_a_usage_error(self):
        code, out, err = self.run_checker(str(self.root / "nowhere.json"))
        self.assertEqual(code, 2, out + err)
        self.assertIn("usage:", err)

    def test_a_graph_that_cannot_be_read_is_a_usage_error(self):
        # not JSON, not an object, no claims, a report that does not exist
        for text in ("not json", "[]", '{"report": "REPORT.md"}', '{"report": "MISSING.md", "claims": []}'):
            with self.subTest(graph=text):
                (self.root / "claims" / "graph.json").write_text(text, encoding="utf-8")
                code, out, err = self.check()
                self.assertEqual(code, 2, out + err)
                self.assertIn("usage:", err)

    def test_the_graph_file_must_be_the_one_argument(self):
        self.graph()
        for args in ((), ("claims/graph.json", "claims/graph.json")):
            with self.subTest(args=args):
                code, out, err = self.run_checker(*args)
                self.assertEqual(code, 2, out + err)
                self.assertIn("usage:", err)


if __name__ == "__main__":
    unittest.main()
