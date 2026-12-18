"""Scoring by the student's rule 10, with an independent quote recheck (plan Task 10), written before
fineprint/score.py and fineprint/recheck.py existed.

Every label row, run result and deliberate result here is SIMULATED: CONSTRUCTED for the test, not
the committed labels and not Claude output. The capture in RecheckTest is made by the real capture
command from CONSTRUCTED board responses (tests/fakes.py)."""

import ast
import contextlib
import gzip
import hashlib
import io
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from fineprint import labelfile, recheck, score
from fineprint.__main__ import main
from fineprint.boards import Board
from fineprint.checks import FLAG_PREFERRED
from fineprint.collect import collect
from fineprint.labelpage import columns
from fineprint.policy import NetworkApproval
from fineprint.tools import CATEGORIES
from tests.fakes import FakeClock, FakeTransport, ashby, ashby_job, ashby_url_key, gh_job, greenhouse
from tests.fakes import Reply as BoardReply

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "labels" / "schema.json").read_text(encoding="utf-8"))
ANSWERED = {"schema": "fineprint-label-conventions/1", "answered": "SIMULATED", "student_words": "SIMULATED",
            "not_stated_alex_meets": "", "sponsorship_silent_alex_meets": "can't tell"}
UNANSWERED = {**ANSWERED, "answered": None, "not_stated_alex_meets": None, "sponsorship_silent_alex_meets": None}
ALL_CAUGHT = [{"case": f"case {n}", "handled": True, "caught": True, "detail": "SIMULATED"} for n in range(1, 7)]


def silent(category):
    return ("not_stated", "can't tell" if category == "sponsorship" else "")


def row(label_id, decision, **cells):
    """One SIMULATED label row; a category not given is not stated."""
    out = {"label_id": label_id, "decision": decision, "reason": "SIMULATED label"}
    for category in CATEGORIES:
        strength, meets = cells.get(category, silent(category))
        out[f"{category}_strength"], out[f"{category}_alex_meets"] = strength, meets
    return out


def tsv(rows):
    names = columns(SCHEMA)
    return "\n".join(["\t".join(names)] + ["\t".join(r.get(name, "") for name in names) for r in rows]) + "\n"


def item(n, stratum="keep", split="held-out"):
    return {"label_id": f"L{n:02d}", "board": "greenhouse/simulated", "key": str(100 + n), "stratum": stratum,
            "split": split}


def record(category, strength="required", flags=(), quote="SIMULATED quote."):
    return {"kind": "record", "category": category, "claim": "SIMULATED claim.", "quote": quote,
            "source_field": "description", "strength": strength, "alternatives": [], "value": {}, "flags": list(flags)}


def abstention(category, reason="not stated"):
    return {"kind": "abstain", "category": category, "reason": reason}


def result(n, outcome, *, resolved=None, exit_=None, stratum="keep", status="read"):
    """One SIMULATED posting result, shaped like run_split's."""
    return {"label_id": f"L{n:02d}", "board": "greenhouse/simulated", "key": str(100 + n), "split": "held-out",
            "stratum": stratum, "status": status, "read_in": "R1",
            "exit": exit_ or ("resolved" if outcome else None),
            "decision": {"outcome": outcome, "reasons": [], "flags": []} if outcome else None,
            "resolved": resolved if resolved is not None else {c: abstention(c) for c in CATEGORIES},
            "unresolved": [], "refusals": [], "turns": 1, "trace": [], "reason": "SIMULATED"}


class ScoreTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def labels(self, rows, conventions=ANSWERED):
        path = self.dir / "labels.tsv"
        path.write_text(tsv(rows), encoding="utf-8")
        self.labels_file = {"path": "labels/labels.tsv", "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        return score.load_labels(path, SCHEMA, conventions)

    def score(self, pairs, *, strata=None, recheck_items=(), deliberate=ALL_CAUGHT, conventions=ANSWERED):
        """pairs: [(label decision, Fine Print outcome)], numbered L01 up; every other line passes, and
        the labels scored are the file the run recorded."""
        strata = strata or ["keep"] * len(pairs)
        rows = [row(f"L{n:02d}", label) for n, (label, _fp) in enumerate(pairs, start=1)]
        labels = self.labels(rows, conventions)
        run = {"run_id": "R1", "split": "held-out", "labels": dict(self.labels_file),
               "results": [result(n, fp, stratum=strata[n - 1]) for n, (_label, fp) in enumerate(pairs, start=1)]}
        sample = {"items": [item(n, strata[n - 1]) for n in range(1, len(pairs) + 1)]}
        return score.score(run, labels, sample, deliberate=deliberate, recheck=list(recheck_items),
                           conventions=conventions, labels_file=dict(self.labels_file))


class DenominatorTest(ScoreTestCase):
    def test_needs_a_person_labels_leave_the_denominator(self):
        pairs = [("worth a look", "worth a look")] * 28 + [("needs a person", "worth a look")] * 2
        scored = self.score(pairs)
        self.assertEqual((scored["scored"], scored["required"], scored["excluded"]), (28, 26, 2))
        self.assertEqual(scored["agreed"], 28)
        self.assertTrue(scored["passed"])

    # Added on 2026-12-17 after the read-only review (finding 4), failing first: the labels were
    # filled by an assistant at the student's request, so the report must not say the student labelled them.
    def test_the_report_does_not_say_who_labelled_the_rows(self):
        pairs = [("worth a look", "worth a look")] * 28 + [("needs a person", "worth a look")] * 2
        scored = self.score(pairs)
        words = " ".join(line["words"] for line in scored["lines"]) + score.report_md(scored)
        self.assertIn("Rows labelled needs a person, left out of the denominator: 2", words)
        self.assertNotIn("the student labelled", words)
        self.assertNotIn("the student label", words.replace("the student labels", ""))

    # Added on 2026-12-17, failing first, on the student's "Use your picks": the code's own words call the
    # labels the committed labels, not the student's. The label conventions are the student's answers
    # (labels/conventions.json), so "the student's label conventions" stays.
    # Widened later on 2026-12-17, failing first: the first version missed a word between "student's"
    # and "label", as in the --labels help, "the student's committed labels".
    def test_no_code_wording_calls_the_labels_the_students(self):
        students_label = re.compile(r"\bstudent(?:'s|s)?\s+(?:[\w-]+\s+){0,2}labels?\b")
        found = []
        for path in sorted((ROOT / "fineprint").glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    words = " ".join(node.value.split()).lower().replace("the student's label conventions", "")
                    if students_label.search(words):
                        found.append(f"{path.name}, line {node.lineno}")
        self.assertEqual(found, [])

    def test_required_count_rounds_up(self):
        for rows, required in ((30, 27), (29, 27), (28, 26), (10, 9), (1, 1)):
            with self.subTest(rows=rows):
                self.assertEqual(score.required_for(rows), required)
                self.assertEqual(self.score([("ruled out", "ruled out")] * rows)["required"], required)

    def test_worth_a_look_against_needs_a_person_is_a_miss(self):
        pairs = [("worth a look", "worth a look")] * 27 + [("worth a look", "needs a person")] * 3
        scored = self.score(pairs)
        self.assertEqual((scored["agreed"], scored["required"]), (27, 27))
        self.assertEqual([m["label_id"] for m in scored["misses"]], ["L28", "L29", "L30"])
        self.assertTrue(scored["passed"])
        scored = self.score(pairs[:26] + [("worth a look", "needs a person")] * 4)
        self.assertFalse(scored["passed"])
        self.assertIn("26 of 30", score.report_md(scored))

    def test_a_posting_not_read_is_a_miss(self):
        scored = self.score([("worth a look", "worth a look")] * 29 + [("worth a look", None)])
        self.assertEqual((scored["agreed"], scored["not_read"]), (29, ["L30"]))


class FailureLinesTest(ScoreTestCase):
    def test_one_false_exclusion_passes_two_fail(self):
        one = self.score([("worth a look", "worth a look")] * 29 + [("worth a look", "ruled out")])
        self.assertEqual([f["label_id"] for f in one["false_exclusions"]], ["L30"])
        self.assertTrue(one["passed"])
        two = self.score([("worth a look", "worth a look")] * 28 + [("worth a look", "ruled out")] * 2)
        self.assertEqual(len(two["false_exclusions"]), 2)
        self.assertFalse(two["passed"])
        report = score.report_md(two)
        self.assertIn("L29", report)
        self.assertIn("L30", report)

    def test_any_unsupported_clearance_fails(self):
        # Per posting: the label rules Alex out, Fine Print says worth a look.
        scored = self.score([("worth a look", "worth a look")] * 29 + [("ruled out", "worth a look")])
        self.assertEqual([u["label_id"] for u in scored["unsupported_clearances"]["postings"]], ["L30"])
        self.assertFalse(scored["passed"])
        # Per requirement: a required citizenship Alex does not meet, under a Fine Print worth a look with no
        # citizenship record. The row is labelled needs a person, so the posting line alone would not catch it.
        rows = [row(f"L{n:02d}", "worth a look") for n in range(1, 30)]
        rows.append(row("L30", "needs a person", citizenship=("required", "no")))
        run = {"run_id": "R1", "split": "held-out",
               "results": [result(n, "worth a look") for n in range(1, 31)]}
        sample = {"items": [item(n) for n in range(1, 31)]}
        scored = score.score(run, self.labels(rows), sample, deliberate=ALL_CAUGHT, recheck=[], conventions=ANSWERED)
        self.assertEqual(scored["unsupported_clearances"]["postings"], [])
        self.assertEqual(scored["unsupported_clearances"]["requirements"],
                         [{"label_id": "L30", "category": "citizenship", "label_strength": "required",
                           "recorded": False}])
        self.assertFalse(scored["passed"])
        self.assertIn("L30", score.report_md(scored))

    def test_accepted_misquote_found_by_the_recheck_fails(self):
        misquote = {"label_id": "L03", "category": "experience", "quote": "SIMULATED changed quote.", "found": False}
        fine = {"label_id": "L04", "category": "education", "quote": "SIMULATED quote.", "found": True}
        scored = self.score([("worth a look", "worth a look")] * 30, recheck_items=[misquote, fine])
        self.assertEqual(scored["accepted_misquotes"], [misquote])
        self.assertFalse(scored["passed"])
        self.assertIn("L03", score.report_md(scored))
        self.assertTrue(self.score([("worth a look", "worth a look")] * 30, recheck_items=[fine])["passed"])

    def test_an_uncaught_deliberate_case_fails(self):
        missed = [dict(case, caught=False) if case["case"] == "case 2" else case for case in ALL_CAUGHT]
        scored = self.score([("worth a look", "worth a look")] * 30, deliberate=missed)
        self.assertEqual(scored["deliberate_uncaught"], ["case 2"])
        self.assertFalse(scored["passed"])
        self.assertIn("case 2", score.report_md(scored))

    # Added on 2026-12-17 after the read-only review (finding 5), failing first, on the student's "Use your
    # picks": beside the planted faults caught, the line gives how the real readings of the same postings
    # handled the patterns, and says that only the caught count belongs to rule 10.
    def test_the_deliberate_line_also_gives_the_real_readings(self):
        cases = [dict(case, handled=handled) for case, handled in zip(ALL_CAUGHT, (True, True, True, False, None, None))]
        readings = "Not part of rule 10: the real readings of the same postings handled 3, missed 1 and left 2 unknown."
        for deliberate, words in ((cases, f"Every planted fault was caught (6 cases). {readings}"),
                                  ([dict(case, caught=case["case"] != "case 2") for case in cases],
                                   f"Uncaught: case 2. {readings}")):
            with self.subTest(words=words):
                scored = self.score([("worth a look", "worth a look")] * 30, deliberate=deliberate)
                line = next(line for line in scored["lines"] if line["name"] == "deliberate")
                self.assertEqual(line["words"], words)
                self.assertIn(words, score.report_md(scored))

    def test_lines_not_checked_do_not_pass(self):
        scored = score.score({"run_id": "R1", "split": "held-out", "results": [result(1, "worth a look")]},
                             self.labels([row("L01", "worth a look")]), {"items": [item(1)]}, conventions=ANSWERED)
        self.assertIsNone(scored["deliberate_uncaught"])
        self.assertIsNone(scored["accepted_misquotes"])
        self.assertFalse(scored["passed"])
        self.assertIn("not checked", score.report_md(scored))


class LabelsFileTest(ScoreTestCase):
    """The labels scored must be the file the run recorded before it read any posting (run_split)."""

    def rescore(self, *, recorded="same", given="same"):
        """The score of 30 postings worth a look, where every line of rule 10 passes, with the labels the
        run recorded and the labels file named to the scorer changed as asked (SIMULATED SHA-256 values)."""
        labels = self.labels([row(f"L{n:02d}", "worth a look") for n in range(1, 31)])
        run = {"run_id": "R1", "split": "held-out",
               "results": [result(n, "worth a look") for n in range(1, 31)]}
        if recorded is not None:
            run["labels"] = dict(self.labels_file) if recorded == "same" else {**self.labels_file, "sha256": recorded}
        named = None if given is None else dict(self.labels_file)
        return score.score(run, labels, {"items": [item(n) for n in range(1, 31)]}, deliberate=ALL_CAUGHT, recheck=[],
                           conventions=ANSWERED, labels_file=named)

    def test_matching_labels_score_as_before(self):
        scored = self.rescore()
        self.assertTrue(scored["passed"])
        self.assertIs(scored["labels_match_run"], True)
        report = score.report_md(scored)
        self.assertIn("**Result: PASS.**", report)
        self.assertIn("- **Labels: pass.**", report)

    def test_labels_changed_after_the_run_do_not_pass(self):
        scored = self.rescore(recorded="0" * 64)
        self.assertFalse(scored["passed"])
        self.assertIs(scored["labels_match_run"], False)
        self.assertTrue(all(line["status"] == "pass" for line in scored["lines"]))       # rule 10 itself passes
        report = score.report_md(scored)
        self.assertIn("**Result: not passed.**", report)
        self.assertNotIn("PASS", report)
        self.assertIn("- **Labels: fail.**", report)
        self.assertIn("changed after the run", report)
        self.assertIn("0" * 64, report)

    def test_a_run_that_recorded_no_labels_does_not_pass(self):
        scored = self.rescore(recorded=None)
        self.assertFalse(scored["passed"])
        report = score.report_md(scored)
        self.assertIn("**Result: not passed.**", report)
        self.assertIn("- **Labels: fail.**", report)
        self.assertIn("recorded no labels file", report)

    def test_labels_not_named_are_not_checked(self):
        scored = self.rescore(given=None)
        self.assertFalse(scored["passed"])
        self.assertIn("- **Labels: not checked.**", score.report_md(scored))


class DiagnosticsTest(ScoreTestCase):
    def test_strata_reported_apart(self):
        pairs = ([("ruled out", "ruled out")] * 10 + [("worth a look", "worth a look")] * 8
                 + [("worth a look", "ruled out")] * 2)
        strata = ["reject"] * 10 + ["keep"] * 10
        scored = self.score(pairs, strata=strata)
        self.assertEqual(scored["by_stratum"]["reject"], {"rows": 10, "scored": 10, "excluded": 0, "agreed": 10})
        self.assertEqual(scored["by_stratum"]["keep"], {"rows": 10, "scored": 10, "excluded": 0, "agreed": 8})
        self.assertEqual(scored["by_stratum"]["fill"], {"rows": 0, "scored": 0, "excluded": 0, "agreed": 0})
        self.assertIn("keep", score.report_md(scored))

    def test_misreads_flags_and_abstentions_are_counted_apart(self):
        rows = [row("L01", "worth a look", experience=("required", "yes"), education=("preferred", "yes"),
                    location=("required", "yes"))]
        resolved = {c: abstention(c) for c in CATEGORIES}
        resolved["experience"] = record("experience", "preferred")                    # a misread
        resolved["education"] = record("education", "required", flags=[FLAG_PREFERRED])  # flagged, counted apart
        resolved["clearance"] = record("clearance", "not_stated")                     # agrees: not stated
        run = {"run_id": "R1", "split": "held-out", "results": [result(1, "worth a look", resolved=resolved)]}
        scored = score.score(run, self.labels(rows), {"items": [item(1)]}, deliberate=ALL_CAUGHT, recheck=[],
                             conventions=ANSWERED)
        self.assertEqual(scored["misreads"], [{"label_id": "L01", "category": "experience", "recorded": "preferred",
                                               "label": "required"}])
        self.assertEqual(scored["misreads_flagged"], [{"label_id": "L01", "category": "education",
                                                       "recorded": "required", "label": "preferred"}])
        location = [a for a in scored["abstentions"] if a["category"] == "location"]
        self.assertEqual(location, [{"label_id": "L01", "category": "location", "reason": "not stated",
                                     "label_strength": "required"}])
        self.assertEqual(len(scored["abstentions"]), 6)

    def test_escalations_reported(self):
        run = {"run_id": "R1", "split": "held-out",
               "results": [result(1, "needs a person", exit_="escalated"), result(2, "worth a look")]}
        scored = score.score(run, self.labels([row("L01", "needs a person"), row("L02", "worth a look")]),
                             {"items": [item(1), item(2)]}, deliberate=ALL_CAUGHT, recheck=[], conventions=ANSWERED)
        self.assertEqual(scored["escalations"], ["L01"])
        self.assertIn("Escalations", score.report_md(scored))


class LabelsTest(ScoreTestCase):
    def test_label_file_is_validated(self):
        rows = [row(f"L{n:02d}", "worth a look") for n in range(1, 10)]
        rows[6]["decision"] = "maybe"
        with self.assertRaises(labelfile.LabelFileError) as caught:
            self.labels(rows)
        self.assertIn("L07", str(caught.exception))
        self.assertIn("decision", str(caught.exception))
        rows = [row("L01", "worth a look", experience=("must have", "yes"))]
        with self.assertRaises(labelfile.LabelFileError) as caught:
            self.labels(rows)
        self.assertIn("experience_strength", str(caught.exception))

    def test_cells_are_read_as_written_in_any_case(self):
        rows = [row("L01", " Worth a look", experience=("Required", "Can’t tell"))]
        labels = self.labels(rows)
        self.assertEqual(labels["L01"]["decision"], "worth a look")
        self.assertEqual(labels["L01"]["experience_strength"], "required")
        self.assertEqual(labels["L01"]["experience_alex_meets"], "can't tell")

    def test_answered_convention_is_checked(self):
        with self.assertRaises(labelfile.LabelFileError) as caught:
            self.labels([row("L01", "worth a look", education=("not_stated", "yes"))])
        self.assertIn("L01", str(caught.exception))
        self.assertIn("education_alex_meets", str(caught.exception))
        with self.assertRaises(labelfile.LabelFileError) as caught:
            self.labels([row("L01", "worth a look", sponsorship=("not_stated", ""))])
        self.assertIn("sponsorship_alex_meets", str(caught.exception))
        self.assertIn("can't tell", str(caught.exception))
        self.labels([row("L01", "worth a look")])                     # the conventions as answered

    def test_unanswered_convention_is_reported_not_guessed(self):
        rows = [row("L01", "worth a look", education=("not_stated", "yes"), sponsorship=("not_stated", ""))]
        labels = self.labels(rows, UNANSWERED)                          # those cells are not checked
        run = {"run_id": "R1", "split": "held-out", "results": [result(1, "worth a look")]}
        scored = score.score(run, labels, {"items": [item(1)]}, deliberate=ALL_CAUGHT, recheck=[],
                             conventions=UNANSWERED)
        self.assertFalse(scored["conventions"]["answered"])
        self.assertIn("not checked", score.report_md(scored))

    def test_a_meets_cell_is_needed_where_the_strength_is_stated(self):
        with self.assertRaises(labelfile.LabelFileError) as caught:
            self.labels([row("L01", "ruled out", citizenship=("required", ""))])
        self.assertIn("citizenship_alex_meets", str(caught.exception))

    def test_the_student_conventions_file(self):
        conventions = score.load_conventions(ROOT / "labels" / "conventions.json")
        self.assertTrue(conventions["answered"])
        self.assertEqual(conventions["not_stated_alex_meets"], "")
        self.assertEqual(conventions["sponsorship_silent_alex_meets"], "can't tell")
        contract = (ROOT / "CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn(conventions["student_words"], contract)
        self.assertTrue(conventions["student_words"].startswith("OK. For a topic the posting"))


class RecheckTest(unittest.TestCase):
    """The independent recheck reads the capture's raw bodies itself."""

    def test_recheck_imports_no_project_code(self):
        tree = ast.parse((ROOT / "fineprint" / "recheck.py").read_text(encoding="utf-8"))
        imported = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported += [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                self.assertEqual(node.level, 0, "no relative import")
                imported.append(node.module or "")
        self.assertTrue(imported)
        self.assertEqual([name for name in imported if name.split(".")[0] in ("fineprint", "jobwatch", "tests")], [])

    def test_recheck_finds_quotes_in_the_raw_capture(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        clock = FakeClock()
        uuid = "6f1e2d3c-4b5a-4c6d-8e7f-0a1b2c3d4e5f"
        boards = [Board("greenhouse", "simulated"), Board("ashby", "simulated")]
        markup = "<h3>Requirements</h3><ul><li>3+ years of <b>Python</b>&nbsp;experience</li></ul>"
        get = FakeTransport(clock, {
            boards[0].url: BoardReply(body=greenhouse(gh_job(101, "ML Engineer &amp; Researcher", "Boston, MA", markup))),
            boards[1].url: BoardReply(body=ashby(ashby_job(uuid, "Data Engineer", "Remote (US)",
                                                           "<p>Must be a US citizen.</p>", board="simulated")))})
        collect("CAP", boards, root, NetworkApproval("CAP", 2), get=get, clock=clock, sleep=clock.advance,
                wall=lambda: "2026-12-14T15:00:00Z")
        capture = root / "runs" / "CAP"
        trace_sha256 = hashlib.sha256((capture / "trace.json").read_bytes()).hexdigest()

        def rec(category, quote, field="description"):
            return {**record(category, quote=quote), "source_field": field}

        results = [
            {"label_id": "L01", "board": "greenhouse/simulated", "key": "101", "decision": {"outcome": "worth a look"},
             "resolved": {"experience": rec("experience", "3+ years of Python experience"),
                          "education": rec("education", "3+ years of Java experience"),
                          "location": rec("location", "Boston, MA", "location"),
                          "clearance": abstention("clearance")}},
            {"label_id": "L02", "board": "ashby/simulated", "key": ashby_url_key(uuid, "simulated"),
             "decision": {"outcome": "ruled out"},
             "resolved": {"citizenship": rec("citizenship", "Must be a US citizen.")}},
            {"label_id": "L03", "board": "greenhouse/simulated", "key": "101", "decision": None, "resolved": {}}]
        run_dir = root / "runs" / "R1"
        run_dir.mkdir(parents=True)
        (run_dir / "results.json").write_text(json.dumps({
            "run_id": "R1", "capture": {"folder": "runs/CAP", "trace_sha256": trace_sha256}, "results": results}),
            encoding="utf-8")
        found = recheck.quotes(run_dir, capture)
        self.assertEqual([(q["label_id"], q["category"], q["found"]) for q in found],
                         [("L01", "experience", True), ("L01", "education", False), ("L01", "location", True),
                          ("L02", "citizenship", True)])
        # A body that does not match the trace's SHA-256 is refused, never read.
        raw = capture / "raw" / "ashby-simulated.body.gz"
        raw.write_bytes(gzip.compress(b'{"jobs": []}'))
        with self.assertRaises(recheck.RecheckError):
            recheck.quotes(run_dir, capture)


class CommandLineTest(unittest.TestCase):
    def test_score_command_writes_a_new_report(self):
        from tests.test_fp_run import CLI_VERSION, FakeClaude, RunProject, no_request
        project = RunProject()
        self.addCleanup(project.cleanup)
        rows = [row(f"L{n:02d}", "worth a look") for n in range(1, 7)]
        rows[3] = row("L04", "ruled out", citizenship=("required", "no"))
        project.write("labels/labels.tsv", tsv(rows))
        shutil.copy(ROOT / "labels" / "conventions.json", project.root / "labels" / "conventions.json")
        self.assertEqual(project.run("R1", transport=FakeClaude())["exit"], "finished")

        def run_main(*argv):
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
                code = main(list(argv), root=project.root, get=no_request, clock=project.clock, wall=project.wall,
                            cli_version=CLI_VERSION)
            return code, printed.getvalue()

        code, printed = run_main("score", "--run", "runs/R1", "--labels", "labels/labels.tsv", "--out", "eval/DEV-1.md")
        self.assertEqual(code, 0, printed)
        report = (project.root / "eval" / "DEV-1.md").read_text(encoding="utf-8")
        self.assertIn("4 of 4", report)
        self.assertIn("not checked", report)                          # no --deliberate run was given
        code, printed = run_main("score", "--run", "runs/R1", "--labels", "labels/labels.tsv", "--out", "eval/DEV-1.md")
        self.assertEqual(code, 1, printed)
        self.assertIn("already exists", printed)
        self.assertIn("- **Labels: pass.**", report)

        # A label changed after the run: the file is still valid, but it is not the one the run recorded.
        rows[0] = {**rows[0], "reason": "SIMULATED label, changed after the run"}
        project.write("labels/labels.tsv", tsv(rows))
        code, printed = run_main("score", "--run", "runs/R1", "--labels", "labels/labels.tsv", "--out", "eval/DEV-2.md")
        self.assertEqual(code, 0, printed)
        self.assertIn("not passed (the labels file is not the one the run recorded)", printed)
        report = (project.root / "eval" / "DEV-2.md").read_text(encoding="utf-8")
        self.assertIn("**Result: not passed.**", report)
        self.assertIn("- **Labels: fail.**", report)


if __name__ == "__main__":
    unittest.main()
