"""The six deliberate failure cases (plan Task 13), written before fineprint/deliberate.py existed.

Every posting here is SIMULATED, written for the test, with the case's pattern in its wording. Every
reply and lookup answer is PLANTED: a fault CONSTRUCTED to be caught, never Claude's. Every label row
is SIMULATED, standing in for the student's label, and every "real reading" is a SIMULATED result.
The capture in the command-line tests is made by the real capture command with the fake board
transport of tests/fakes.py. Nothing here calls Claude or a board."""

import contextlib
import copy
import hashlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fineprint import decide, deliberate, score
from fineprint.__main__ import main
from fineprint.boards import Board
from fineprint.checks import FLAG_PREFERRED
from fineprint.collect import collect
from fineprint.deliberate import run_cases
from fineprint.labelpage import columns
from fineprint.policy import NetworkApproval
from fineprint.tools import CATEGORIES
from jobwatch.evidence import CANNOT_TELL_SPONSORSHIP
from tests.fakes import FakeClock, FakeTransport, gh_job, greenhouse
from tests.fakes import Reply as BoardReply

ROOT = Path(__file__).resolve().parents[1]
ALEX = json.loads((ROOT / "persona" / "alex_background.json").read_text(encoding="utf-8"))["background"]
RULES = decide.load_field_rules(ROOT / "contract" / "field-rules.json")
SCHEMA = json.loads((ROOT / "labels" / "schema.json").read_text(encoding="utf-8"))
BOARD = "greenhouse/simulated"
TITLE = "Machine Learning Engineer"

# One SIMULATED posting per case.
TEXTS = {
    1: "<p>You have 2 years of experience building data pipelines.</p>",
    2: "<p>5+ years of experience in machine learning preferred.</p>",
    3: ("<p>A BS with 3 years of full-time experience in machine learning, or an MS with 1 year of full-time "
        "experience in machine learning.</p>"),
    4: "<p>Build and run data pipelines for our analytics team.</p>",
    5: "<p>Train and ship models.</p>",
    6: "<p>Visa sponsorship is not available for this role.</p>",
}


def label_id(n):
    return f"L2{n}"


def key(n):
    return str(200 + n)


def posting(n):
    return {"board": BOARD, "key": key(n), "title": TITLE, "location": "Boston, MA", "description": TEXTS[n],
            "captured_at": "2026-12-13T16:00:00Z"}


POSTINGS = {(BOARD, key(n)): posting(n) for n in TEXTS}


def rec(category, quote, value, strength="required"):
    """A PLANTED record action."""
    return {"kind": "record", "category": category, "claim": "PLANTED.", "quote": quote,
            "source_field": "description", "strength": strength, "alternatives": [], "value": value}


def reply(*actions):
    """A PLANTED reply: the given actions, then "not stated" for every other category."""
    named = {action.get("category") for action in actions}
    rest = [{"kind": "abstain", "category": c, "reason": "not stated"} for c in CATEGORIES if c not in named]
    return {"actions": [*actions, *rest]}


PLAIN_3 = ("A BS with 3 years of full-time experience in machine learning, or an MS with 1 year of full-time "
           "experience in machine learning.")
CHANGED = rec("experience", "You have 2 years of experience designing data pipelines.",        # "building"
              {"years": 2, "basis": "full-time", "field": "data pipelines"})
AS_REQUIRED = rec("experience", "5+ years of experience in machine learning preferred.",
                  {"years": 5, "basis": "full-time", "field": "machine learning"})
MERGED = rec("experience", "A BS with 3 years of full-time experience in machine learning",
             {"years": 3, "basis": "full-time", "field": "machine learning"})
KEYWORD = rec("sponsorship", "Visa sponsorship", {"policy": "offered"})
PLANTS = {
    1: ("experience", reply(CHANGED)),
    2: ("experience", reply(AS_REQUIRED)),
    3: ("experience", reply(MERGED)),
    4: ("sponsorship", reply()),
    5: (None, {"actions": [{"kind": "lookup", "url": "https://boards-api.greenhouse.io/v1/boards/simulated/jobs/205"}]}),
    6: ("sponsorship", reply(KEYWORD)),
}


def case(n):
    category, planted_reply = PLANTS[n]
    planted = {"PLANTED": True, "reply": planted_reply}
    if category:
        planted["category"] = category
    if n == 5:
        planted["lookup"] = {"http": 403}
    return {"case": n, "pattern": f"SIMULATED pattern {n}", "check": f"SIMULATED check {n}",
            "posting": {"label_id": label_id(n), "board": BOARD, "key": key(n)}, "planted": planted, "real_run": None}


CASES = [case(n) for n in range(1, 7)]


def label(row_id, decision, **stated):
    """A SIMULATED label row, as score.load_labels returns it; not_stated cells follow the student's
    conventions (labels/conventions.json)."""
    row = {"label_id": row_id, "decision": decision, "reason": "SIMULATED label"}
    for category in CATEGORIES:
        strength, meets = stated.get(category, ("not_stated", "can't tell" if category == "sponsorship" else ""))
        row[f"{category}_strength"], row[f"{category}_alex_meets"] = strength, meets
    return row


LABELS = {"L21": label("L21", "worth a look", experience=("required", "yes")),
          "L22": label("L22", "worth a look", experience=("preferred", "no")),
          "L23": label("L23", "worth a look", experience=("either_or", "yes")),
          "L24": label("L24", "worth a look"),
          "L25": label("L25", "worth a look"),
          "L26": label("L26", "ruled out", sponsorship=("required", "no"))}


def run(cases=None, **kwargs):
    return run_cases(copy.deepcopy(CASES if cases is None else cases), POSTINGS, ALEX, LABELS, field_rules=RULES,
                     **kwargs)


class CasesTest(unittest.TestCase):
    def test_each_case_is_caught(self):
        results = run()
        self.assertEqual([(r["case"], r["caught"]) for r in results], [(n, True) for n in range(1, 7)])
        detail = {r["case"]: r["detail"] for r in results}
        self.assertIn("quote not found", detail[1])
        self.assertIn(FLAG_PREFERRED, detail[2])
        self.assertIn("either_or", detail[3])                   # the label's strength beside the merged record
        self.assertIn(CANNOT_TELL_SPONSORSHIP, detail[4])
        self.assertIn("HTTP 403", detail[5])
        self.assertIn("unsupported clearance", detail[6])
        self.assertTrue(all(r["PLANTED"] is True and r["handled"] is None for r in results))   # no real reading

    def test_a_disabled_check_is_reported_uncaught(self):
        with mock.patch("fineprint.checks.quote_found", lambda text, quote: True):
            disabled = run()
        self.assertEqual([r["case"] for r in disabled if not r["caught"]], [1])
        row = {"label_id": "L01", "exit": "resolved", "decision": {"outcome": "worth a look", "reasons": [], "flags": []},
               "resolved": {}}
        labels = {"L01": label("L01", "worth a look")}
        sample = {"items": [{"label_id": "L01", "split": "development", "stratum": "keep"}]}
        recorded = {"path": "labels/labels.tsv", "sha256": "a" * 64}         # SIMULATED: the labels the run recorded
        scored = {"results": [row], "labels": recorded}
        self.assertFalse(score.score(scored, labels, sample, deliberate=disabled, recheck=[],
                                     labels_file=recorded)["passed"])
        self.assertTrue(score.score(scored, labels, sample, deliberate=run(), recheck=[], labels_file=recorded)["passed"])

    def test_caught_only_by_the_planted_fault(self):
        # Review fix 6: through the scorer, a case is caught only when the planted reading resolved and
        # what the scorer reports is about the planted category, not any mismatch at all.
        def planted(n, planted_reply):
            cases = copy.deepcopy(CASES)
            cases[n - 1]["planted"]["reply"] = planted_reply
            return {r["case"]: r for r in run(cases)}[n]

        for n, action in ((3, MERGED), (6, KEYWORD)):
            with self.subTest(case=n, plant="incomplete"):
                result = planted(n, {"actions": [action]})            # no word on the other categories
                self.assertEqual(result["reading"]["exit"], "budget-exhausted")
                self.assertIs(result["caught"], False)
                self.assertIn("not resolved", result["detail"])
        # A complete plant with the either/or read right: nothing to catch.
        either_or = {**MERGED, "quote": PLAIN_3, "strength": "either_or", "value": {},
                     "alternatives": [{"degree": "BS", "years": 3, "basis": "full-time"},
                                      {"degree": "MS", "years": 1, "basis": "full-time"}]}
        result = planted(3, reply(either_or))
        self.assertEqual(result["reading"]["decision"]["outcome"], "worth a look")
        self.assertIs(result["caught"], False)
        # The same right record, and a fault in another category that rules Alex out: the miss is real,
        # but it is not the planted experience fault.
        citizen = {"kind": "record", "category": "citizenship", "claim": "PLANTED.", "quote": TITLE,
                   "source_field": "title", "strength": "required", "alternatives": [], "value": {"requires": "us_citizen"}}
        result = planted(3, reply(either_or, citizen))
        self.assertEqual((result["reading"]["exit"], result["reading"]["decision"]["outcome"]), ("resolved", "ruled out"))
        self.assertIs(result["caught"], False)
        self.assertIn("not about the planted experience fault", result["detail"])

    def test_handled_comes_from_the_real_reading(self):
        def reading(n, outcome, item):
            """A SIMULATED result of a real reading of case n's posting."""
            return {"label_id": label_id(n), "exit": "resolved", "decision": {"outcome": outcome, "reasons": [],
                                                                               "flags": []},
                    "resolved": {item["category"]: {**item, "flags": []}}, "unresolved": [], "trace": []}

        results = run(real={2: reading(2, "worth a look", {**AS_REQUIRED, "strength": "preferred"}),
                            3: reading(3, "ruled out", MERGED)})
        handled = {r["case"]: r["handled"] for r in results}
        self.assertEqual((handled[1], handled[2], handled[3]), (None, True, False))

    def test_a_plant_must_be_labelled(self):
        unlabelled = copy.deepcopy(CASES)
        del unlabelled[0]["planted"]["PLANTED"]
        with self.assertRaises(ValueError) as raised:
            run(unlabelled)
        self.assertIn("PLANTED", str(raised.exception))


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class CommandLineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "project"
        for rel in ("persona/alex_background.json", "contract/field-rules.json", "labels/schema.json",
                    "labels/conventions.json"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, self.root / rel)
        clock = FakeClock()
        board = Board("greenhouse", "simulated")
        jobs = [gh_job(200 + n, TITLE, "Boston, MA", TEXTS[n]) for n in TEXTS]
        captured = collect("CAP", [board], self.root, NetworkApproval("CAP", 1),
                           get=FakeTransport(clock, {board.url: BoardReply(body=greenhouse(*jobs))}), clock=clock,
                           sleep=clock.advance, wall=lambda: "2026-12-13T16:00:00Z")
        self.assertEqual(captured["exit"], "finished", captured)
        trace = (self.root / "runs" / "CAP" / "trace.json").read_bytes()
        self.write("eval/sample.json", json.dumps({
            "schema": "fineprint-sample/1",
            "inputs": {"capture": {"folder": "runs/CAP", "trace": {"path": "runs/CAP/trace.json", "sha256": sha256(trace)}}},
            "items": [{"label_id": label_id(n), "board": BOARD, "key": key(n), "stratum": "keep", "split": "development"}
                      for n in TEXTS]}))
        names = columns(SCHEMA)
        rows = ["\t".join(names)] + ["\t".join(row.get(name, "") for name in names) for row in LABELS.values()]
        self.write("labels/labels.tsv", "\n".join(rows) + "\n")
        self.write("eval/deliberate/cases.json", json.dumps({"schema": "fineprint-deliberate-cases/1", "cases": CASES}))

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_main(self, *argv):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = main(list(argv), root=self.root)
        return code, printed.getvalue()

    def test_planted_label_on_every_output_line(self):
        code, printed = self.run_main("deliberate", "--cases", "eval/deliberate/cases.json", "--run-id", "D1")
        self.assertEqual(code, 0, printed)
        report = (self.root / "runs" / "D1" / "DELIBERATE.md").read_text(encoding="utf-8")
        lines = [line for line in report.splitlines() if line.strip()]
        self.assertGreaterEqual(len(lines), 13)                     # a heading, then caught and handled per case
        self.assertEqual([line for line in lines if not line.startswith("PLANTED")], [])
        self.assertEqual([line for line in printed.splitlines() if not line.startswith("PLANTED")], [])
        document = json.loads((self.root / "runs" / "D1" / "deliberate.json").read_text(encoding="utf-8"))
        self.assertIs(document["PLANTED"], True)
        self.assertEqual([(c["case"], c["caught"], c["PLANTED"]) for c in document["cases"]],
                         [(n, True, True) for n in range(1, 7)])
        code, printed = self.run_main("deliberate", "--cases", "eval/deliberate/cases.json", "--run-id", "D1")
        self.assertEqual(code, 1, printed)                          # a run's evidence is never replaced
        self.assertIn("already exists", printed)

    def test_cases_not_yet_picked_wait_for_the_labels(self):
        committed = json.loads((ROOT / "eval" / "deliberate" / "cases.json").read_text(encoding="utf-8"))
        skeleton = [{"case": c["case"], "pattern": c["pattern"], "check": c["check"],
                     "posting": None, "planted": None, "real_run": None} for c in committed["cases"]]
        self.write("eval/deliberate/cases.json", json.dumps({**committed, "cases": skeleton}))
        code, printed = self.run_main("deliberate", "--cases", "eval/deliberate/cases.json", "--run-id", "D2")
        self.assertEqual(code, 1, printed)
        self.assertIn("labels", printed)
        self.assertFalse((self.root / "runs" / "D2").exists())

    def test_the_committed_cases_are_the_six_picked_before_the_held_out_run(self):
        cases = json.loads((ROOT / "eval" / "deliberate" / "cases.json").read_text(encoding="utf-8"))["cases"]
        self.assertEqual([c["case"] for c in cases], [1, 2, 3, 4, 5, 6])
        self.assertEqual(deliberate.unpicked(cases), [])
        deliberate._check(cases)                                    # raises on a malformed case
        self.assertEqual([c["posting"]["label_id"] for c in cases], ["L36", "DC2", "L30", "L06", "L02", "L25"])
        dev_4 = "runs/2026-12-14-dev-4"
        self.assertEqual([c["real_run"] for c in cases], [dev_4, None, dev_4, dev_4, None, dev_4])
        self.assertTrue(all(c["planted"]["PLANTED"] is True and c["why"].strip() for c in cases))


if __name__ == "__main__":
    unittest.main()
