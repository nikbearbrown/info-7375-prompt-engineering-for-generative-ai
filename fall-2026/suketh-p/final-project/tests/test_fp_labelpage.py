"""The blind labelling page and the label template (DESIGN.md 5.2; plan Task 8), written before
fineprint/labelpage.py and labels/schema.json existed.

Every posting here is CONSTRUCTED, and every sample is a hand-made dict in the shape
fineprint/sample.py writes. The extra fields on the sample items (a score, a fate, a model's
answer) are there to show that the page leaves them out. The command-line tests make their
capture with the capture command and a fake transport (tests/fakes.py), so nothing is sent."""

import contextlib
import copy
import html
import io
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from fineprint.__main__ import main
from fineprint.boards import Board
from fineprint.collect import collect
from fineprint.labelpage import build
from fineprint.policy import NetworkApproval
from jobwatch.screen import Item
from tests.fakes import ANTHROPIC_URL, FakeClock, FakeTransport, Project, Reply, gh_job, greenhouse
from tests.helpers import ROOT

SCHEMA = json.loads((ROOT / "labels" / "schema.json").read_text(encoding="utf-8"))
# The student's rule 1 (received 2026-12-13 13:21 EST; CONTRACT.md once committed): the nine kinds of
# requirement that can rule Alex out, in that order.
CATEGORIES = ("experience", "education", "graduation_window", "work_authorization", "citizenship",
              "clearance", "sponsorship", "location", "start_date")
DEFAULT_COLUMNS = (["label_id", "decision", "reason"]
                   + [f"{category}_{suffix}" for category in CATEGORIES for suffix in ("strength", "alex_meets")])
HIDDEN = ("keep", "fill", "reject", "held-out", "held out", "development", "score", "fate", "kept", "stratum", "split")
CAPTURED = "2026-12-13T15:00:00Z"


def posting(n, title=None, description=None, location="San Francisco, CA"):
    return Item(board="greenhouse/acme", key=str(4000 + n), title=title or f"Machine Learning Engineer {n}",
                location=location, captured_at=CAPTURED,
                description=description or f"<h3>About the role</h3><p>You build data pipelines with team {n}.</p>")


def sample_of(pairs):
    """A sample in fineprint/sample.py's shape, for (label_id, posting) pairs, with fields the page must not show."""
    items = [{"label_id": label_id, "board": item.board, "key": item.key, "stratum": ("keep", "fill", "reject")[n % 3],
              "split": ("held-out", "development")[n % 2], "score": 3, "fate": "kept", "reasons": ["score"],
              "model_answer": "MODEL SAYS RULED OUT"} for n, (label_id, item) in enumerate(pairs)]
    return {"schema": "fineprint-sample/1", "seed": "s", "counts": {"pools": {"keep": 1, "reject": 1}}, "items": items}


class LabelPageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.out = self.base / "labels"

    def build(self, pairs, schema=SCHEMA):
        page_path, template_path = build(sample_of(pairs), dict(pairs), schema, self.out)
        self.assertEqual((page_path, template_path),
                         (self.out / "LABEL-POSTINGS.html", self.out / "labels-template.tsv"))
        return page_path.read_text(encoding="utf-8"), template_path.read_text(encoding="utf-8")

    def test_page_has_no_stratum_split_score_or_model_output(self):
        own_words = "We kept the score of every test."
        pairs = [(f"L{n:02d}", posting(n)) for n in range(1, 7)]
        pairs[2] = ("L03", posting(3, description=f"<p>{own_words}</p>"))
        page, _ = self.build(pairs)
        self.assertIn(own_words, page)                          # the posting's own words are shown as they are
        outside = page.replace(own_words, "").lower()
        for word in HIDDEN + ("model says",):
            with self.subTest(word=word):
                self.assertNotIn(word, outside)

    def test_posting_markup_is_escaped(self):
        item = posting(1, title="Engineer <script>alert(2)</script>", location="R&D <b>Lab</b>",
                       description="<h3>Nice to have</h3><p>Build &amp; ship.</p><script>alert(1)</script>"
                                   "<p>Teams of x &lt; 10.</p>")
        page, _ = self.build([("L01", item)])
        self.assertNotIn("<script", page.lower())
        self.assertIn("Engineer &lt;script&gt;alert(2)&lt;/script&gt;", page)
        self.assertIn("R&amp;D &lt;b&gt;Lab&lt;/b&gt;", page)
        for shown in ("Build &amp; ship.", "alert(1)", "Teams of x &lt; 10."):
            self.assertIn(shown, page)
        self.assertRegex(page, r'class="heading"[^>]*>Nice to have<')     # a heading stays visible as a heading
        for loads_something in ("<link", "<img", "<iframe", "<object", "<embed", "src=", "url(", "@import"):
            self.assertNotIn(loads_something, page.lower())
        self.assertTrue(all(target.startswith("#") for target in re.findall(r'href="([^"]*)"', page)))

    def test_template_rows_match_ids(self):
        pairs = [("L03", posting(3)), ("L01", posting(1)), ("L02", posting(2))]
        page, template = self.build(pairs)
        self.assertTrue(template.endswith("\n"))
        rows = [line.split("\t") for line in template.splitlines()]
        self.assertEqual(rows[0], DEFAULT_COLUMNS)
        self.assertEqual(rows[1:], [[label_id] + [""] * (len(DEFAULT_COLUMNS) - 1) for label_id in ("L01", "L02", "L03")])
        where = [page.index(f'id="{label_id}"') for label_id in ("L01", "L02", "L03")]
        self.assertEqual(where, sorted(where))

        with self.assertRaises(FileExistsError):                # labels are never written over
            build(sample_of(pairs), dict(pairs), SCHEMA, self.out)
        for items_by_id in ({}, {"L09": posting(8)}):           # a missing posting, or another posting
            with self.subTest(items_by_id=items_by_id):
                with self.assertRaises(ValueError):
                    build(sample_of([("L09", posting(9))]), items_by_id, SCHEMA, self.base / "other")

    def test_strength_values_are_the_interface_tokens(self):
        """The student's labels are compared with Fine Print's records by code, so a label's strength
        is spelled as INTERFACE.md spells a record's (review of 293bfeaa, Minor 9)."""
        line = next(line for line in (ROOT / "INTERFACE.md").read_text(encoding="utf-8").splitlines()
                    if line.startswith("- `strength`:"))
        strength = next(c for c in SCHEMA["category_columns"] if c["suffix"] == "strength")
        self.assertEqual(strength["values"], re.findall(r'`"([^"]+)"`', line))

    def test_schema_drives_columns(self):
        self.assertEqual({c["name"]: c["values"] for c in SCHEMA["posting_columns"]},
                         {"decision": ["worth a look", "ruled out", "needs a person"], "reason": None})
        self.assertEqual({c["suffix"]: c["values"] for c in SCHEMA["category_columns"]},
                         {"strength": ["required", "preferred", "either_or", "not_stated"],
                          "alex_meets": ["yes", "no", "can't tell"]})
        schema = copy.deepcopy(SCHEMA)
        schema["categories"].append({"name": "security_clearance", "meaning": "A clearance the role asks for."})
        page, template = self.build([("L01", posting(1))], schema)
        header = template.splitlines()[0].split("\t")
        self.assertEqual(header, DEFAULT_COLUMNS + ["security_clearance_strength", "security_clearance_alex_meets"])
        for shown in header + ["A clearance the role asks for.", "worth a look", "either_or", "can't tell"]:
            with self.subTest(shown=shown):
                self.assertIn(html.escape(shown), page)          # the legend comes from the schema


class CommandLineTest(unittest.TestCase):
    """python3 -B -m fineprint label-page, after collect (fake transport), exposure and sample."""

    def setUp(self):
        self.project = Project()
        self.addCleanup(self.project.cleanup)
        self.root = self.project.root
        for folder, name in (("variants", "v0.2-experience-minimum.json"), ("labels", "schema.json")):
            (self.root / folder).mkdir()
            shutil.copy(ROOT / folder / name, self.root / folder)
        jobs = ([gh_job(100 + n, "Machine Learning Engineer", "San Francisco, CA", f"<h3>About</h3><p>Team {n}.</p>")
                 for n in range(4)] + [gh_job(200 + n, "Software Engineer", "New York, NY", f"<p>Python. Posting {n}.</p>")
                                       for n in range(4)])                # each its own text: no twins
        clock = FakeClock()
        result = collect("R1", [Board("greenhouse", "anthropic")], self.root, NetworkApproval.parse("R1:1"),
                         get=FakeTransport(clock, {ANTHROPIC_URL: Reply(body=greenhouse(*jobs))}), clock=clock,
                         sleep=clock.advance, wall=lambda: CAPTURED)
        self.assertEqual(result["exit"], "finished")
        earlier = self.project.base / "extracted-js5"
        earlier.mkdir()
        (earlier / "notes.md").write_text("Nothing about these postings.\n", encoding="utf-8")
        for argv in (("exposure", "--capture", "runs/R1", "--folder", f"js5={earlier}", "--commit", "js5=41098bdf"),
                     ("sample", "--capture", "runs/R1", "--seed", "s", "--fallback", "role-level")):
            code, printed = self.run_main(*argv)
            self.assertEqual(code, 0, printed)

    def run_main(self, *argv):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = main(list(argv), root=self.root)
        return code, printed.getvalue()

    def test_command_builds_the_page_from_the_sample(self):
        code, printed = self.run_main("label-page", "--sample", "eval/sample.json")
        self.assertEqual(code, 0, printed)
        ids = [item["label_id"] for item in json.loads((self.root / "eval/sample.json").read_text())["items"]]
        self.assertEqual(len(ids), 8)
        page = (self.root / "labels/LABEL-POSTINGS.html").read_text(encoding="utf-8")
        rows = (self.root / "labels/labels-template.tsv").read_text(encoding="utf-8").splitlines()[1:]
        self.assertEqual([row.split("\t")[0] for row in rows], ids)
        self.assertEqual(re.findall(r'<section id="(L[0-9]+)"', page), ids)
        self.assertIn("Machine Learning Engineer", page)

        code, printed = self.run_main("label-page", "--sample", "eval/sample.json")
        self.assertEqual(code, 1)
        self.assertIn("labels/LABEL-POSTINGS.html already exists", printed)

    def test_command_refuses_a_capture_that_changed_after_the_sample(self):
        trace = self.root / "runs/R1/trace.json"
        trace.write_text(trace.read_text(encoding="utf-8") + " ", encoding="utf-8")
        code, printed = self.run_main("label-page", "--sample", "eval/sample.json")
        self.assertEqual(code, 1)
        self.assertIn("runs/R1/trace.json", printed)
        self.assertFalse((self.root / "labels/LABEL-POSTINGS.html").exists())


if __name__ == "__main__":
    unittest.main()
