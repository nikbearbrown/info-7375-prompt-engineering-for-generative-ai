"""Running a split, live or replayed (plan Task 9), written before fineprint/run.py existed.

Each test builds a temporary project: a SIMULATED capture made by the real capture command with the
fake board transport of tests/fakes.py (every board response CONSTRUCTED), a small SIMULATED sample
and labels file, and FakeClaude, which stands in for `claude -p` and returns SIMULATED replies,
CONSTRUCTED for the test. Every approval is a SIMULATED fixture. Nothing here calls Claude or a board."""

import contextlib
import datetime as dt
import gzip
import hashlib
import io
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fineprint import decide, labelfile, prompt
from fineprint.__main__ import main
from fineprint.boards import Board
from fineprint.collect import collect
from fineprint.labelpage import columns
from fineprint.policy import NetworkApproval
from fineprint.run import run_split
from fineprint.state import State
from fineprint.tools import CATEGORIES
from fineprint.transport import Reply, TransportError
from tests.fakes import GH_404_BODY, FakeClock, FakeTransport, ashby, ashby_job, ashby_url_key, gh_job, greenhouse
from tests.fakes import Reply as BoardReply

ROOT = Path(__file__).resolve().parents[1]
ALEX = json.loads((ROOT / "persona" / "alex_background.json").read_text(encoding="utf-8"))["background"]
SCHEMA = json.loads((ROOT / "labels" / "schema.json").read_text(encoding="utf-8"))
GH, AB = Board("greenhouse", "simulated"), Board("ashby", "simulated")
UUID_C, UUID_E = "6f1e2d3c-4b5a-4c6d-8e7f-0a1b2c3d4e5f", "0b9a8c7d-6e5f-4a3b-9c2d-1e0f9a8b7c6d"
KEY_C, KEY_E = ashby_url_key(UUID_C, "simulated"), ashby_url_key(UUID_E, "simulated")
OWN_101 = "https://boards-api.greenhouse.io/v1/boards/simulated/jobs/101"
START = dt.datetime(2026, 12, 14, 15, 0, 0, tzinfo=dt.timezone.utc)
CLI_VERSION = "2.1.291 (Claude Code)"

# The SIMULATED sample, deliberately not in label order. Development: L01, L03, L04, L06.
ITEMS = [
    {"label_id": "L04", "board": "greenhouse/simulated", "key": "103", "stratum": "keep", "split": "development"},
    {"label_id": "L01", "board": "greenhouse/simulated", "key": "101", "stratum": "keep", "split": "development"},
    {"label_id": "L05", "board": "ashby/simulated", "key": KEY_E, "stratum": "fill", "split": "held-out"},
    {"label_id": "L03", "board": "ashby/simulated", "key": KEY_C, "stratum": "reject", "split": "development"},
    {"label_id": "L02", "board": "greenhouse/simulated", "key": "102", "stratum": "keep", "split": "held-out"},
    {"label_id": "L06", "board": "greenhouse/simulated", "key": "104", "stratum": "reject", "split": "development"},
]
TITLES = {"L01": "Machine Learning Engineer A", "L02": "Data Engineer B", "L03": "ML Engineer C",
          "L04": "AI Engineer D", "L05": "Inference Engineer E", "L06": "Software Engineer F"}
DEVELOPMENT = ["L01", "L03", "L04", "L06"]
LABELS = {"L01": "worth a look", "L02": "worth a look", "L03": "worth a look", "L04": "ruled out",
          "L05": "needs a person", "L06": "worth a look"}


def abstain(category):
    return {"kind": "abstain", "category": category, "reason": "not stated"}


ALL_ABSTAIN = json.dumps({"actions": [abstain(c) for c in CATEGORIES]})
CITIZEN = json.dumps({"actions": [
    {"kind": "record", "category": "citizenship", "claim": "US citizens only.", "quote": "Applicants must be US citizens.",
     "source_field": "description", "strength": "required", "alternatives": [], "value": {"requires": "us_citizen"}}
    if c == "citizenship" else abstain(c) for c in CATEGORIES]})
LOOKUP_101 = json.dumps({"actions": [{"kind": "lookup", "url": OWN_101}]})


def envelope(text):
    """The shape of `claude -p --output-format json` output, CONSTRUCTED."""
    return json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": text})


class FakeClaude:
    """SIMULATED: stands in for fineprint.transport.ClaudeCode. Answers by the posting's title (a
    queue of reply texts per title, then ALL_ABSTAIN); RAW answers are printed as stdout without an
    envelope, and an exception in the queue is raised, as a call that could not be made. `seconds`
    moves the fake clock per call."""

    RAW = "raw:"

    def __init__(self, answers=None, clock=None, seconds=0.0):
        self.answers = {title: list(replies) for title, replies in (answers or {}).items()}
        self.titles, self.clock, self.seconds = [], clock, seconds

    def send(self, system, user):
        title = re.search(r"^Title: (.*)$", user, re.M).group(1)
        self.titles.append(title)
        if self.clock is not None:
            self.clock.advance(self.seconds)
        queue = self.answers.get(title) or []
        text = queue.pop(0) if queue else (CITIZEN if title == TITLES["L04"] else ALL_ABSTAIN)
        if isinstance(text, BaseException):
            raise text
        stdout = text[len(self.RAW):] if text.startswith(self.RAW) else envelope(text)
        return Reply(0, stdout, "", "2026-12-14T15:00:00Z", "2026-12-14T15:00:05Z")


class NoClaude:
    """Fails the test if a model call is attempted."""

    def __init__(self):
        self.titles = []

    def send(self, system, user):
        raise AssertionError("no model call may be made here")


def no_request(url, deadline):
    raise AssertionError(f"no request may be sent here: {url}")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class RunProject:
    """A disposable project: persona, field rules, schema, a SIMULATED capture (runs/CAP), sample and labels."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve() / "project"
        for rel in ("persona/alex_background.json", "contract/field-rules.json", "labels/schema.json",
                    "labels/conventions.json"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, self.root / rel)
        self.clock = FakeClock()
        boards = FakeTransport(self.clock, {
            GH.url: BoardReply(body=greenhouse(
                gh_job(101, TITLES["L01"], "New York, NY", "<p>Build models.</p>"),
                gh_job(102, TITLES["L02"], "Boston, MA", "<p>Load data.</p>"),
                gh_job(103, TITLES["L04"], "Austin, TX", "<p>Applicants must be US citizens.</p>"),
                gh_job(104, TITLES["L06"], "Remote", "<p>Write services.</p>"))),
            AB.url: BoardReply(body=ashby(ashby_job(UUID_C, TITLES["L03"], "Seattle, WA", "<p>Serve models.</p>",
                                                    board="simulated"),
                                          ashby_job(UUID_E, TITLES["L05"], "Denver, CO", "<p>Scale inference.</p>",
                                                    board="simulated")))})
        captured = collect("CAP", [GH, AB], self.root, NetworkApproval("CAP", 2), get=boards, clock=self.clock,
                           sleep=self.clock.advance, wall=self.wall)
        assert captured["exit"] == "finished", captured
        self.capture_dir = self.root / "runs" / "CAP"
        trace = self.capture_dir / "trace.json"
        self.sample = {"schema": "fineprint-sample/1", "inputs": {"capture": {
            "folder": "runs/CAP", "trace": {"path": "runs/CAP/trace.json", "sha256": sha256(trace.read_bytes())},
            "raw": [{"path": f"runs/CAP/{name}", "sha256": sha256((self.capture_dir / name).read_bytes())}
                    for name in ("raw/greenhouse-simulated.body.gz", "raw/ashby-simulated.body.gz")]}},
            "items": ITEMS}
        self.write("eval/sample.json", json.dumps(self.sample, indent=2))
        self.write_labels(LABELS)
        self.field_rules = decide.load_field_rules(self.root / "contract" / "field-rules.json")

    def cleanup(self):
        self._tmp.cleanup()

    def wall(self):
        return (START + dt.timedelta(seconds=self.clock() - 1000.0)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def write_labels(self, decisions, rel="labels/labels.tsv", changes=None):
        """SIMULATED label rows: each decision given, every category not stated as the student's
        conventions write it (labels/conventions.json); `changes` maps a label ID to cells written instead."""
        names = columns(SCHEMA)
        rows = ["\t".join(names)]
        for label_id in sorted(decisions):
            cells = {"label_id": label_id, "decision": decisions[label_id], "reason": "SIMULATED label"}
            for category in CATEGORIES:
                cells[f"{category}_strength"] = "not_stated"
                cells[f"{category}_alex_meets"] = "can't tell" if category == "sponsorship" else ""
            cells.update((changes or {}).get(label_id, {}))
            rows.append("\t".join(cells.get(name, "") for name in names))
        self.write(rel, "\n".join(rows) + "\n")

    def run(self, run_id, split="development", *, approval="default", replay_from=None, lookups=0, transport=None,
            get=no_request, labels="labels/labels.tsv"):
        if approval == "default":
            approval = None if replay_from else f"{run_id}:20"
        return run_split(run_id, split, self.root, sample=self.sample, capture_dir=self.capture_dir,
                         labels_path=self.root / labels, background=ALEX, field_rules=self.field_rules,
                         approval=NetworkApproval.parse(approval) if approval else None,
                         replay_from=self.root / replay_from if replay_from else None, lookups=lookups,
                         transport=transport, get=get, clock=self.clock, wall=self.wall, cli_version=CLI_VERSION)

    def results(self, run_id):
        return json.loads((self.root / "runs" / run_id / "results.json").read_text(encoding="utf-8"))

    def files(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}


class RunTestCase(unittest.TestCase):
    def setUp(self):
        self.project = RunProject()
        self.addCleanup(self.project.cleanup)
        self.root = self.project.root

    def outcomes(self, result):
        return {r["label_id"]: (r["decision"] or {}).get("outcome") for r in result["results"]}

    def statuses(self, result):
        return {r["label_id"]: r["status"] for r in result["results"]}


class BeforeReadingTest(RunTestCase):
    def test_no_approval_no_model_call(self):
        for approval in (None, "R2:10", "R1:151"):
            with self.subTest(approval=approval):
                claude = FakeClaude()
                result = self.project.run("R1", approval=approval, transport=claude)
                self.assertEqual(result["exit"], "error")
                self.assertEqual(claude.titles, [])
                self.assertFalse((self.root / "runs" / "R1").exists())

    def test_existing_run_id_refused(self):
        (self.root / "runs" / "R1").mkdir(parents=True)
        (self.root / "runs" / "R1" / "earlier.txt").write_text("an earlier run's evidence", encoding="utf-8")
        claude = FakeClaude()
        result = self.project.run("R1", transport=claude)
        self.assertEqual(result["exit"], "error")
        self.assertIn("runs/R1 already exists", result["reason"])
        self.assertEqual(claude.titles, [])
        self.assertEqual([p.name for p in (self.root / "runs" / "R1").iterdir()], ["earlier.txt"])

    def test_labels_must_exist_before_reading(self):
        claude = FakeClaude()
        result = self.project.run("R1", transport=claude, labels="labels/missing.tsv")
        self.assertEqual(result["exit"], "error")
        self.assertIn("labels/missing.tsv", result["reason"])
        self.project.write_labels({**LABELS, "L03": ""})
        result = self.project.run("R1", transport=claude)
        self.assertEqual(result["exit"], "error")
        self.assertIn("L03", result["reason"])
        self.assertEqual(claude.titles, [])
        self.assertFalse((self.root / "runs" / "R1").exists())
        # Only the split's rows must have a decision.
        self.project.write_labels({**LABELS, "L02": ""})
        self.assertEqual(self.project.run("R1", transport=claude)["exit"], "finished")

    def test_labels_must_be_complete_and_valid_before_reading(self):
        # Every row of the split is checked as the scorer checks it (labels/schema.json and the
        # student's conventions), so a label cannot be finished after the run's output is seen.
        for n, (changes, words) in enumerate((
                ({"L03": {"experience_strength": ""}}, ("L03", "experience_strength", "empty")),
                ({"L04": {"citizenship_strength": "required"}}, ("L04", "citizenship_alex_meets")),
                ({"L06": {"education_alex_meets": "yes"}}, ("L06", "education_alex_meets")),
                ({"L01": {"location_strength": "must"}}, ("L01", "location_strength", "must"))), start=1):
            with self.subTest(changes=changes):
                claude = FakeClaude()
                self.project.write_labels(LABELS, changes=changes)
                result = self.project.run(f"R{n}", transport=claude)
                self.assertEqual(result["exit"], "error")
                for word in words:
                    self.assertIn(word, result["reason"])
                self.assertEqual(claude.titles, [])
                self.assertFalse((self.root / "runs" / f"R{n}").exists())
        # Rows outside the split are the held-out run's to check.
        self.project.write_labels(LABELS, changes={"L02": {"experience_strength": ""}})
        self.assertEqual(self.project.run("R9", transport=FakeClaude())["exit"], "finished")

    def test_held_out_needs_the_frozen_prompt(self):
        claude = FakeClaude()
        result = self.project.run("H1", "held-out", transport=claude)
        self.assertEqual(result["exit"], "error")
        self.assertIn("eval/frozen-prompt.json", result["reason"])
        self.project.write("eval/frozen-prompt.json", json.dumps({"version": prompt.PROMPT_VERSION, "sha256": "0" * 64}))
        result = self.project.run("H1", "held-out", transport=claude)
        self.assertEqual(result["exit"], "error")
        self.assertIn("does not match", result["reason"])
        self.assertEqual(claude.titles, [])
        self.project.write("eval/frozen-prompt.json", json.dumps({"version": prompt.PROMPT_VERSION,
                                                                  "sha256": prompt.version_sha256()}))
        result = self.project.run("H1", "held-out", transport=claude)
        self.assertEqual(result["exit"], "finished", result["reason"])
        self.assertEqual(claude.titles, [TITLES["L02"], TITLES["L05"]])


class ReadingTest(RunTestCase):
    def test_reads_only_the_split_in_label_order(self):
        claude = FakeClaude()
        result = self.project.run("R1", transport=claude)
        self.assertEqual(result["exit"], "finished", result["reason"])
        self.assertEqual(claude.titles, [TITLES[label_id] for label_id in DEVELOPMENT])
        self.assertEqual([r["label_id"] for r in result["results"]], DEVELOPMENT)
        self.assertEqual({r["split"] for r in result["results"]}, {"development"})
        self.assertEqual(self.outcomes(result), {"L01": "worth a look", "L03": "worth a look", "L04": "ruled out",
                                                 "L06": "worth a look"})
        saved = self.project.results("R1")
        self.assertEqual([r["label_id"] for r in saved["results"]], DEVELOPMENT)
        self.assertEqual(saved["labels"], {"path": "labels/labels.tsv", "sha256": sha256(
            (self.root / "labels" / "labels.tsv").read_bytes())})
        self.assertEqual(saved["prompt"], {"version": prompt.PROMPT_VERSION, "sha256": prompt.version_sha256()})
        self.assertEqual(result["used"]["calls"], 4)
        posting = saved["results"][0]["posting"]
        self.assertEqual((posting["board"], posting["key"], posting["title"]), ("greenhouse/simulated", "101",
                                                                                TITLES["L01"]))
        summary = (self.root / "runs" / "R1" / "RESULTS.md").read_text(encoding="utf-8")
        self.assertNotIn("Build models", summary)                                 # counts only
        self.assertNotIn(TITLES["L01"], summary)
        trace = [json.loads(line) for line in (self.root / "runs" / "R1" / "trace.jsonl").read_text(
            encoding="utf-8").splitlines()]
        self.assertEqual(trace[0]["event"], "start")
        self.assertEqual(trace[-1]["event"], "end")
        self.assertEqual([e["label_id"] for e in trace if e["event"] == "posting"], DEVELOPMENT)

    def test_reply_saved_before_it_is_parsed(self):
        # The model's own replies, which cannot be read: the posting is read, and ends model-error.
        claude = FakeClaude({TITLES["L01"]: ["this is not JSON", "this is not JSON either"]})
        result = self.project.run("R1", transport=claude)
        replies = self.root / "runs" / "R1" / "replies"
        for turn, text in ((1, "this is not JSON"), (2, "this is not JSON either")):
            saved = json.loads((replies / f"L01-t{turn}.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["reply"]["stdout"], envelope(text))
            self.assertEqual(saved["cli_version"], CLI_VERSION)
        first = result["results"][0]
        self.assertEqual((first["label_id"], first["status"], first["exit"], first["decision"]["outcome"]),
                         ("L01", "read", "model-error", "needs a person"))
        self.assertEqual(result["exit"], "finished")                    # one model error does not stop the run

    def test_two_model_errors_in_a_row_stop_the_run(self):
        bad = ["not JSON", "not JSON"]
        claude = FakeClaude({TITLES["L01"]: bad, TITLES["L03"]: list(bad)})
        result = self.project.run("R1", transport=claude)
        self.assertEqual(result["exit"], "error")
        self.assertIn("model-error", result["reason"])
        self.assertEqual(self.statuses(result), {"L01": "read", "L03": "read", "L04": "not read", "L06": "not read"})
        self.assertEqual(len(claude.titles), 4)
        self.assertTrue((self.root / "runs" / "R1" / "results.json").is_file())

    def test_call_limit_stops_with_budget_exhausted(self):
        claude = FakeClaude()
        result = self.project.run("R1", approval="R1:3", transport=claude)
        self.assertEqual(result["exit"], "budget-exhausted")
        self.assertEqual(len(claude.titles), 3)
        self.assertEqual(self.statuses(result), {"L01": "read", "L03": "read", "L04": "read", "L06": "not read"})
        self.assertEqual(result["used"]["calls"], 3)

    def test_day_cap(self):
        state = State.load(self.root / "state" / "fineprint.json")
        state.add_calls("2026-12-14", 148)
        state.save()
        claude = FakeClaude()
        result = self.project.run("R1", transport=claude)
        self.assertEqual(result["exit"], "budget-exhausted")
        self.assertIn("150", result["reason"])
        self.assertEqual(len(claude.titles), 2)
        self.assertEqual(State.load(self.root / "state" / "fineprint.json").calls_on("2026-12-14"), 150)

    def test_time_limit_stops_incomplete(self):
        claude = FakeClaude(clock=self.project.clock, seconds=1300.0)
        result = self.project.run("R1", transport=claude)
        self.assertEqual(result["exit"], "incomplete")
        self.assertEqual(self.statuses(result), {"L01": "read", "L03": "read", "L04": "read", "L06": "not read"})

    def test_resume_skips_postings_already_read(self):
        first = FakeClaude()
        self.assertEqual(self.project.run("R1", approval="R1:2", transport=first)["exit"], "budget-exhausted")
        second = FakeClaude()
        result = self.project.run("R2", approval="R2:10", transport=second)
        self.assertEqual(result["exit"], "finished", result["reason"])
        self.assertEqual(second.titles, [TITLES["L04"], TITLES["L06"]])
        self.assertEqual(self.statuses(result), {"L01": "carried", "L03": "carried", "L04": "read", "L06": "read"})
        self.assertEqual({r["label_id"]: r["read_in"] for r in result["results"]},
                         {"L01": "R1", "L03": "R1", "L04": "R2", "L06": "R2"})
        self.assertEqual(self.outcomes(result)["L04"], "ruled out")
        state = State.load(self.root / "state" / "fineprint.json")
        self.assertEqual(state.result_for("greenhouse/simulated", "101", "development")["run_id"], "R1")
        self.assertEqual(state.result_for("greenhouse/simulated", "103", "development")["result_path"],
                         "runs/R2/results/L04.json")

    def test_a_changed_prompt_reads_the_development_split_again(self):
        # Tuning happens on the development set (DESIGN 5.4), so a posting read with another prompt is
        # read again with the new one.
        self.project.run("R1", transport=FakeClaude())
        claude = FakeClaude()
        with mock.patch.object(prompt, "USER_TEMPLATE", prompt.USER_TEMPLATE.replace("Read the posting", "Read it")):
            result = self.project.run("R2", transport=claude)
        self.assertEqual(result["exit"], "finished", result["reason"])
        self.assertEqual(claude.titles, [TITLES[label_id] for label_id in DEVELOPMENT])
        self.assertEqual(self.statuses(result), {label_id: "read" for label_id in DEVELOPMENT})
        state = State.load(self.root / "state" / "fineprint.json")
        self.assertEqual(state.result_for("greenhouse/simulated", "101", "development")["run_id"], "R2")
        start = json.loads((self.root / "runs" / "R2" / "trace.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(start["read_again"], {label_id: "R1" for label_id in DEVELOPMENT})

    def test_a_held_out_result_stands_whatever_the_prompt(self):
        self.project.write("eval/frozen-prompt.json", json.dumps({"version": prompt.PROMPT_VERSION,
                                                                  "sha256": prompt.version_sha256()}))
        self.assertEqual(self.project.run("H1", "held-out", approval="H1:1", transport=FakeClaude())["exit"],
                         "budget-exhausted")
        # The frozen prompt replaced after the fact: the held-out posting read with the old one is not read again.
        claude = FakeClaude()
        with mock.patch.object(prompt, "USER_TEMPLATE", prompt.USER_TEMPLATE.replace("Read the posting", "Read it")):
            self.project.write("eval/frozen-prompt.json", json.dumps({"version": prompt.PROMPT_VERSION,
                                                                      "sha256": prompt.version_sha256()}))
            result = self.project.run("H2", "held-out", approval="H2:10", transport=claude)
        self.assertEqual(result["exit"], "finished", result["reason"])
        self.assertEqual(claude.titles, [TITLES["L05"]])
        self.assertEqual(self.statuses(result), {"L02": "carried", "L05": "read"})

    def test_writes_only_the_run_folder_and_state(self):
        before = self.project.files()
        self.project.run("R1", transport=FakeClaude())
        after = self.project.files()
        changed = sorted(rel for rel in after if before.get(rel) != after[rel])
        self.assertTrue(changed)
        self.assertEqual([rel for rel in changed if not rel.startswith("runs/R1/") and rel != "state/fineprint.json"],
                         [])
        self.assertEqual([rel for rel in before if rel not in after], [])


class FailedCallTest(RunTestCase):
    """Review fix 8: a call that fails (transport.TransportError) is not the model's answer. The run
    stops at once, the posting is stopped, not read, and a resumed run reads it again. Every failure
    here is SIMULATED."""

    def test_a_failed_call_stops_the_run_and_the_posting_is_read_again(self):
        claude = FakeClaude({TITLES["L03"]: [TransportError("SIMULATED usage limit reached")]})
        result = self.project.run("R1", transport=claude)
        self.assertEqual(result["exit"], "error")
        for word in ("L03", "SIMULATED usage limit reached"):
            self.assertIn(word, result["reason"])
        self.assertEqual(self.statuses(result), {"L01": "read", "L03": "stopped", "L04": "not read",
                                                 "L06": "not read"})
        stopped = {r["label_id"]: r for r in result["results"]}["L03"]
        self.assertEqual((stopped["exit"], stopped["decision"], stopped["read_in"]), ("call-failed", None, "R1"))
        self.assertEqual(claude.titles, [TITLES["L01"], TITLES["L03"]])
        saved = json.loads((self.root / "runs" / "R1" / "replies" / "L03-t1.json").read_text(encoding="utf-8"))
        self.assertIsNone(saved["reply"]["returncode"])                 # saved as a reply with no return code
        self.assertFalse((self.root / "runs" / "R1" / "results" / "L03.json").exists())
        # A resumed run, under a new run ID, reads L03 again and the postings after it, and carries L01.
        claude = FakeClaude()
        resumed = self.project.run("R2", transport=claude)
        self.assertEqual(resumed["exit"], "finished", resumed["reason"])
        self.assertEqual(self.statuses(resumed), {"L01": "carried", "L03": "read", "L04": "read", "L06": "read"})
        self.assertEqual(claude.titles, [TITLES["L03"], TITLES["L04"], TITLES["L06"]])

    def test_output_that_is_not_a_reply_envelope_is_a_failed_call(self):
        # Words the claude command printed in place of its envelope, or an error it reported in one.
        reported = json.dumps({"type": "result", "subtype": "error", "is_error": True, "result": "SIMULATED limit"})
        for n, stdout in enumerate(("raw:SIMULATED words, not the envelope", "raw:" + reported), start=1):
            with self.subTest(stdout=stdout):
                claude = FakeClaude({TITLES["L01"]: [stdout]})
                result = self.project.run(f"R{n}", transport=claude)
                self.assertEqual(result["exit"], "error")
                self.assertEqual(self.statuses(result), {"L01": "stopped", "L03": "not read", "L04": "not read",
                                                         "L06": "not read"})
                self.assertEqual(claude.titles, [TITLES["L01"]])

    def test_a_replay_stops_where_the_call_failed(self):
        self.project.run("R1", transport=FakeClaude({TITLES["L03"]: [TransportError("SIMULATED: no reply")]}))
        replayed = self.project.run("R3", replay_from="runs/R1", transport=NoClaude())
        self.assertEqual(replayed["exit"], "error")
        for word in ("L03", "SIMULATED: no reply"):
            self.assertIn(word, replayed["reason"])
        self.assertEqual(self.statuses(replayed), {"L01": "replayed", "L03": "stopped", "L04": "not read",
                                                   "L06": "not read"})
        self.assertEqual({r["label_id"]: r["exit"] for r in replayed["results"]}["L03"], "call-failed")
        self.assertIs(replayed["replay"]["same_decisions"], True)


class ReplayTest(RunTestCase):
    def test_replay_gives_the_same_decisions(self):
        self.project.run("R1", transport=FakeClaude())
        state_before = (self.root / "state" / "fineprint.json").read_bytes()
        result = self.project.run("R2", replay_from="runs/R1", transport=NoClaude())
        self.assertEqual(result["exit"], "finished", result["reason"])
        self.assertEqual(result["replay"]["same_decisions"], True)
        self.assertEqual(result["replay"]["differences"], [])
        self.assertEqual(self.outcomes(result), self.outcomes(self.project.results("R1")))
        self.assertEqual([r["decision"] for r in result["results"]],
                         [r["decision"] for r in self.project.results("R1")["results"]])
        self.assertFalse((self.root / "runs" / "R2" / "replies").exists())          # no new reply was made
        self.assertEqual((self.root / "state" / "fineprint.json").read_bytes(), state_before)
        self.assertEqual(self.project.results("R2")["replay"]["from"], "runs/R1")

    def test_replay_refuses_a_changed_prompt(self):
        self.project.run("R1", transport=FakeClaude())
        with mock.patch.object(prompt, "USER_TEMPLATE", prompt.USER_TEMPLATE.replace("Read the posting", "Read it")):
            result = self.project.run("R2", replay_from="runs/R1", transport=NoClaude())
        self.assertEqual(result["exit"], "error")
        self.assertIn("ReplayMismatch", result["reason"])
        self.assertIn("L01", result["reason"])

    def test_live_lookup_saved_and_replayed(self):
        claude = FakeClaude({TITLES["L01"]: [LOOKUP_101]})
        board = FakeTransport(self.project.clock, {OWN_101: BoardReply(status=404, body=GH_404_BODY)})
        result = self.project.run("R1", lookups=1, transport=claude, get=board)
        first = result["results"][0]
        self.assertEqual((first["exit"], first["reason"]), ("escalated", "posting gone at its own address (HTTP 404)"))
        lookups = self.root / "runs" / "R1" / "lookups"
        self.assertEqual(gzip.decompress((lookups / "L01.body.gz").read_bytes()), GH_404_BODY)
        saved = json.loads((lookups / "L01.json").read_text(encoding="utf-8"))
        self.assertEqual((saved["url"], saved["http"], saved["state"], saved["sha256"]),
                         (OWN_101, 404, "gone", sha256(GH_404_BODY)))
        self.assertEqual(board.urls(), [OWN_101])
        self.assertEqual(result["used"]["lookups"], 1)
        replay = self.project.run("R2", replay_from="runs/R1", transport=NoClaude(), get=no_request)
        self.assertEqual(replay["replay"]["same_decisions"], True, replay["reason"])


class LabelFileTest(unittest.TestCase):
    """The student's filled template, read the way a spreadsheet saves it (SIMULATED rows)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "labels.tsv"

    def read(self, data):
        self.path.write_bytes(data)
        return labelfile.read(self.path)

    def test_a_spreadsheet_export_reads(self):
        # A byte-order mark, CRLF line ends, a quoted cell holding a tab and quotes, and a blank line.
        table = self.read('﻿label_id\tdecision\treason\r\nL01\tWorth  a Look \t"says ""5+ years""\tthen more"'
                          '\r\n\r\nL02\truled out\r\n'.encode("utf-8"))
        self.assertEqual(table["columns"], ["label_id", "decision", "reason"])
        self.assertEqual(sorted(table["rows"]), ["L01", "L02"])
        self.assertEqual(table["rows"]["L01"]["reason"], 'says "5+ years"\tthen more')
        self.assertEqual(table["rows"]["L02"]["reason"], "")                      # a short row is padded
        self.assertEqual(labelfile.normal(table["rows"]["L01"]["decision"]), "worth a look")

    def test_normal_text(self):
        self.assertEqual(labelfile.normal("  Can’t   TELL "), "can't tell")

    def test_bad_files_are_refused(self):
        for data, words in ((b"decision\treason\nworth a look\tx\n", "label_id"),
                            (b"label_id\tdecision\nL01\truled out\nL01\tworth a look\n", "L01 twice"),
                            (b"label_id\tdecision\nL01\truled out\textra\n", "more cells"),
                            (b"label_id\tdecision\n\truled out\n", "no label_id")):
            with self.subTest(words=words):
                with self.assertRaises(labelfile.LabelFileError) as caught:
                    self.read(data)
                self.assertIn(words, str(caught.exception))


class CommandLineTest(RunTestCase):
    def run_main(self, *argv, transport=None):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = main(list(argv), root=self.root, get=no_request, clock=self.project.clock, wall=self.project.wall,
                        transport=transport, cli_version=CLI_VERSION)
        return code, printed.getvalue()

    def test_run_and_replay_commands(self):
        code, printed = self.run_main("run", "--split", "development", "--run-id", "R1", "--approve", "R1:16",
                                      "--labels", "labels/labels.tsv", transport=FakeClaude())
        self.assertEqual(code, 0, printed)
        self.assertIn("finished", printed)
        self.assertIn("runs/R1/RESULTS.md", printed)
        code, printed = self.run_main("run", "--split", "development", "--run-id", "R2", "--replay", "runs/R1",
                                      "--labels", "labels/labels.tsv", transport=NoClaude())
        self.assertEqual(code, 0, printed)
        self.assertIn("same decisions: yes", printed)

    def test_run_needs_an_approval_or_a_replay(self):
        code, printed = self.run_main("run", "--split", "development", "--run-id", "R1", "--labels",
                                      "labels/labels.tsv", transport=FakeClaude())
        self.assertEqual(code, 2, printed)
        code, printed = self.run_main("run", "--split", "development", "--run-id", "R1", "--approve", "R1:4",
                                      "--replay", "runs/R0", "--labels", "labels/labels.tsv", transport=FakeClaude())
        self.assertEqual(code, 2, printed)
        self.assertFalse((self.root / "runs" / "R1").exists())

    def test_freeze_prompt_writes_version_and_hash(self):
        code, printed = self.run_main("freeze-prompt", "--out", "eval/frozen-prompt.json")
        self.assertEqual(code, 0, printed)
        frozen = json.loads((self.root / "eval" / "frozen-prompt.json").read_text(encoding="utf-8"))
        self.assertEqual(frozen, {"version": prompt.PROMPT_VERSION, "sha256": prompt.version_sha256()})
        code, printed = self.run_main("freeze-prompt", "--out", "eval/frozen-prompt.json")
        self.assertEqual(code, 1, printed)                                   # never replaced
        self.assertIn("already exists", printed)


if __name__ == "__main__":
    unittest.main()
