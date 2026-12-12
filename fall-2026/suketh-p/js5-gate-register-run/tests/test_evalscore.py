"""jobwatch/evalscore.py: the student's labels set beside the agent's screening verdicts, and the
counts over the whole live run: skipped ÷ evaluated, with the escalated and deferred counts, false
keeps and false skips beside the rate (APPROVAL.md, "Evaluation and change test").

Written before the module exists. Every posting, label, capture, lookup and memory here is made
up (SYNTHETIC)."""

import gzip
import hashlib
import html
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from jobwatch import evalscore, postingchecks

CAPTURED = "2026-12-11T14:42:38Z"
REMEMBERED_AT = "2026-11-24T22:36:19Z"


def gh(key, title, where, text):
    return {"id": key, "title": title, "location": {"name": where},
            "absolute_url": f"https://job-boards.greenhouse.io/alpha/jobs/{key}",
            "content": html.escape(f"<p>{text}</p>")}


ALPHA = [gh(11, "Machine Learning Engineer", "Boston, MA", "Visa sponsorship is decided case by case."),
         gh(12, "Data Engineer", "London, UK", "Build pipelines."),
         gh(13, "ML Engineer", "Seattle, WA", "U.S. citizenship is required for this role."),
         gh(14, "AI Engineer", "Seattle, WA", "Build things.")]


def record(key, fate, rank=None, reasons=()):
    """A filter audit record, with only the fields the scorer reads."""
    return {"board": "greenhouse/alpha", "key": str(key), "fate": fate, "rank": rank, "reasons": list(reasons),
            "review_reasons": [], "filter_version": "v0.2"}


AUDIT = [record(11, "kept", 1), record(12, "rejected", reasons=["location"]), record(13, "kept", 2),
         record(14, "kept", 3)]
# 21 and 22 are remembered from the latest capture in memory and missing today; 31 only from an older one.
MEMORY = {"schema": "jobwatch-state/3", "facts": [
    {"board": "greenhouse/alpha", "fact_type": "listed", "posting_key": key, "captured_at": REMEMBERED_AT}
    for key in ("11", "12", "13", "14", "21", "22")] + [
    {"board": "greenhouse/alpha", "fact_type": "listed", "posting_key": "31", "captured_at": "2026-11-08T21:00:00Z"}]}
CANDIDATES = {"schema": "js5-eval-candidates/1", "candidates": [
    {"eval_id": eval_id, "board": "greenhouse/alpha", "key": key, "title": title}
    for eval_id, key, title in (("E01", "13", "ML Engineer"), ("E02", "11", "Machine Learning Engineer"),
                                ("E03", "21", "Research Engineer"), ("E04", "14", "AI Engineer"),
                                ("E05", "12", "Data Engineer"))]}
LABELS = (("E01", "13", "skip"), ("E02", "11", "keep"), ("E03", "21", "skip"), ("E04", "14", "skip"),
          ("E05", "12", "keep"))


def lookup(key, outcome, status, at):
    return {"board": "greenhouse/alpha", "key": key, "role": "remembered-missing", "status": status,
            "outcome": outcome, "requested_at": at, "raw": f"raw/greenhouse-alpha-{key}.body.gz",
            "sha256": hashlib.sha256(f"answer {key}".encode("utf-8")).hexdigest()}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Project(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.root = root
        self.capture = root / "runs" / "capture"
        (self.capture / "raw").mkdir(parents=True)
        body = json.dumps({"jobs": ALPHA}).encode("utf-8")
        (self.capture / "raw/greenhouse-alpha.body.gz").write_bytes(gzip.compress(body))
        self.write(self.capture / "trace.json", {"run_id": "capture", "events": [
            {"event": "request", "board": "greenhouse/alpha", "at": CAPTURED, "status": 200, "outcome": "usable",
             "raw": "raw/greenhouse-alpha.body.gz", "sha256": hashlib.sha256(body).hexdigest()}]})
        self.audit = root / "audit" / "audit.jsonl"
        self.audit.parent.mkdir()
        self.audit.write_text("".join(json.dumps(r) + "\n" for r in AUDIT), encoding="utf-8")
        self.lookups = root / "runs" / "lookups"
        self.lookups.mkdir()
        self.write(self.lookups / "trace.json", {"run_id": "lookups", "items": [
            lookup("21", "not found", 404, "2026-12-11T14:43:15Z"), lookup("11", "open", 200, "2026-12-11T14:43:30Z")]})
        self.memory = root / "state.json"
        self.write(self.memory, MEMORY)
        self.candidates = root / "eval" / "candidates.json"
        self.candidates.parent.mkdir()
        self.write(self.candidates, CANDIDATES)
        self.labels = root / "eval" / "labels.json"
        self.write_labels()

    def write(self, path, data):
        path.write_text(json.dumps(data), encoding="utf-8")

    def write_labels(self, labels=LABELS):
        self.write(self.labels, {"schema": "js5-eval-labels/1", "labelled_by": "the student",
                                 "candidates": {"path": "eval/candidates.json", "sha256": sha(self.candidates)},
                                 "labels": [{"eval_id": e, "board": "greenhouse/alpha", "key": k, "label": label,
                                             "reason": "SYNTHETIC"} for e, k, label in labels]})

    def score(self):
        return evalscore.score(labels=self.labels, candidates=self.candidates, capture=self.capture,
                               audit=self.audit, lookups=[self.lookups], memory=self.memory)


class OutcomeTest(unittest.TestCase):
    def test_each_label_and_verdict_pair_has_one_outcome(self):
        cases = {("skip", "skip"): "agree", ("keep", "keep"): "agree", ("skip", "keep"): "false keep",
                 ("keep", "skip"): "false skip", ("keep", "escalate"): "escalated",
                 ("skip", "escalate"): "escalated", ("keep", "defer"): "deferred", ("skip", "defer"): "deferred"}
        for (label, verdict), expected in cases.items():
            with self.subTest(label=label, verdict=verdict):
                self.assertEqual(evalscore.outcome(label, verdict), expected)


class TallyTest(unittest.TestCase):
    def test_the_counts_and_the_half_skipped_target(self):
        self.assertEqual(evalscore.tally(["skip", "skip", "escalate", "keep"]),
                         {"evaluated": 4, "skipped": 2, "escalated": 1, "deferred": 0, "kept": 1,
                          "target_met": True})
        self.assertFalse(evalscore.tally(["skip", "defer", "keep"])["target_met"])

    def test_nothing_evaluated_does_not_meet_the_target(self):
        self.assertEqual(evalscore.tally([]), {"evaluated": 0, "skipped": 0, "escalated": 0, "deferred": 0,
                                               "kept": 0, "target_met": False})


class ChallengeSetTest(Project):
    def test_each_label_is_set_beside_the_filter_and_the_agent(self):
        items = {i["eval_id"]: i for i in self.score()["challenge"]["items"]}
        self.assertEqual({e: (i["label"], i["filter"], i["verdict"], i["outcome"]) for e, i in items.items()}, {
            "E01": ("skip", "kept", "skip", "agree"),
            "E02": ("keep", "kept", "escalate", "escalated"),
            "E03": ("skip", "not in the capture", "skip", "agree"),
            "E04": ("skip", "kept", "keep", "false keep"),
            "E05": ("keep", "rejected (location)", "skip", "false skip")})
        self.assertEqual(items["E01"]["reasons"], ["authorization mismatch (citizen-or-clearance)"])
        self.assertEqual(items["E03"]["reasons"], ["unavailable at its own address (checked 2026-12-11T14:43:15Z)"])
        self.assertEqual(items["E04"]["reasons"], [postingchecks.SILENT_NOTE])
        self.assertEqual(items["E05"]["reasons"], ["the filter rejects it (location)", "location mismatch (London, UK)",
                                                   postingchecks.SILENT_NOTE])
        self.assertEqual((items["E03"]["board"], items["E03"]["key"], items["E03"]["title"]),
                         ("greenhouse/alpha", "21", "Research Engineer"))

    def test_the_counts_false_keeps_false_skips_and_the_filter_alone(self):
        challenge = self.score()["challenge"]
        self.assertEqual(challenge["counts"], {"evaluated": 5, "skipped": 3, "escalated": 1, "deferred": 0,
                                               "kept": 1, "target_met": True})
        self.assertEqual({k: challenge[k] for k in ("agree", "false_keeps", "false_skips", "escalated", "deferred")},
                         {"agree": ["E01", "E03"], "false_keeps": ["E04"], "false_skips": ["E05"],
                          "escalated": ["E02"], "deferred": []})
        self.assertEqual(challenge["filter_alone"], {"kept": ["E01", "E02", "E04"], "review": [], "rejected": ["E05"],
                                                     "not in the capture": ["E03"], "false_keeps": ["E01", "E04"],
                                                     "false_skips": ["E05"]})


class WholeRunTest(Project):
    def test_the_capture_and_every_posting_remembered_from_the_latest_capture_are_counted(self):
        run = self.score()["run"]
        self.assertEqual(run["rows"], [
            {"postings": "listed in the capture", "evaluated": 4, "skipped": 2, "escalated": 1, "deferred": 0,
             "kept": 1, "target_met": True},
            {"postings": "remembered, not in the capture, looked up", "evaluated": 1, "skipped": 1,
             "escalated": 0, "deferred": 0, "kept": 0, "target_met": True},
            {"postings": "remembered, not in the capture, not looked up", "evaluated": 1, "skipped": 0,
             "escalated": 0, "deferred": 1, "kept": 0, "target_met": False}])
        self.assertEqual(run["total"], {"evaluated": 6, "skipped": 3, "escalated": 1, "deferred": 1, "kept": 1,
                                        "target_met": True})

    def test_what_the_checks_skip_after_the_filter_and_what_is_left_in_rank_order(self):
        run = self.score()["run"]
        self.assertEqual(run["skipped_beyond_the_filter"], [
            {"board": "greenhouse/alpha", "key": "13", "title": "ML Engineer",
             "reasons": ["authorization mismatch (citizen-or-clearance)"]}])
        self.assertEqual([(p["rank"], p["key"], p["title"], p["verdict"]) for p in run["not_skipped"]],
                         [(1, "11", "Machine Learning Engineer", "escalate"), (3, "14", "AI Engineer", "keep")])
        self.assertEqual(run["not_skipped"][0]["reasons"], ["sponsorship wording is hedged"])


class InputsTest(Project):
    def test_labels_made_for_other_candidates_are_refused(self):
        changed = json.loads(json.dumps(CANDIDATES))
        changed["candidates"][4]["title"] = "Data Platform Engineer"
        self.write(self.candidates, changed)
        with self.assertRaisesRegex(ValueError, "candidates.json"):
            self.score()

    def test_a_label_that_names_another_posting_than_its_candidate_is_refused(self):
        self.write_labels(tuple((e, "14" if e == "E02" else k, label) for e, k, label in LABELS))
        with self.assertRaisesRegex(ValueError, "E02"):
            self.score()

    def test_an_audit_that_lists_other_postings_than_the_capture_is_refused(self):
        self.audit.write_text("".join(json.dumps(r) + "\n" for r in AUDIT[:3]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "audit"):
            self.score()


class CommandTest(Project):
    def test_the_command_writes_results_json_and_results_md(self):
        out = self.root / "eval-out"
        argv = ["--labels", str(self.labels), "--candidates", str(self.candidates), "--capture", str(self.capture),
                "--audit", str(self.audit), "--lookups", str(self.lookups), "--memory", str(self.memory),
                "--out", str(out)]
        with redirect_stdout(io.StringIO()) as printed:
            evalscore.main(argv)
        self.assertEqual(printed.getvalue().splitlines(), [
            "eval: 3 of 5 (60.0%) skipped; escalated 1, deferred 0, kept 1; false keeps 1, false skips 1",
            "run: 3 of 6 (50.0%) skipped; escalated 1, deferred 1, kept 1",
            f"  written: {out.as_posix()}/results.json, {out.as_posix()}/RESULTS.md"])
        results = json.loads((out / "results.json").read_text(encoding="utf-8"))
        self.assertEqual(results["schema"], "js5-eval-results/1")
        self.assertEqual(results["inputs"]["labels"], {"path": self.labels.as_posix(), "sha256": sha(self.labels)})
        self.assertEqual(results["inputs"]["audit"], {"path": self.audit.as_posix(), "sha256": sha(self.audit),
                                                      "filter_version": "v0.2"})
        self.assertEqual((results["challenge"], results["run"]), (self.score()["challenge"], self.score()["run"]))
        page = (out / "RESULTS.md").read_text(encoding="utf-8").splitlines()
        for line in ("Skipped ÷ evaluated: 3 of 5 (60.0%). Target, at least half skipped: met.",
                     "| E04 | greenhouse/alpha 14 | AI Engineer | skip | kept | keep | false keep |",
                     "| The whole live run | 6 | 3 | 1 | 1 | 1 | 3 of 6 (50.0%) |",
                     "| remembered, not in the capture, not looked up | 1 | 0 | 0 | 1 | 0 | 0 of 1 (0.0%) |",
                     "| 3 | greenhouse/alpha 14 | AI Engineer | keep | " + postingchecks.SILENT_NOTE + " |"):
            with self.subTest(line=line):
                self.assertIn(line, page)


class AfterTheCodeTest(Project):
    """Written after the code, for what statement sweep 5 found (evidence/test-runs/)."""

    def write_audit(self, records):
        self.audit.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")

    def test_a_posting_the_filter_holds_for_review_shows_its_review_reasons(self):
        held = dict(record(11, "review", 1), review_reasons=["location unresolved"])
        self.write_audit([held] + AUDIT[1:])
        challenge = self.score()["challenge"]
        items = {i["eval_id"]: i for i in challenge["items"]}
        self.assertEqual(items["E02"]["filter"], "review (location unresolved)")
        self.assertEqual(challenge["filter_alone"]["review"], ["E02"])

    def test_labels_for_other_eval_ids_than_the_candidates_are_refused(self):
        self.write_labels(tuple(("E06" if e == "E05" else e, k, label) for e, k, label in LABELS))
        with self.assertRaisesRegex(ValueError, "different eval IDs"):
            self.score()

    def test_the_run_lists_follow_the_filter_rank_not_the_key(self):
        self.write_audit([record(11, "kept", 3), record(12, "kept", 4), record(13, "kept", 2), record(14, "kept", 1)])
        run = self.score()["run"]
        self.assertEqual([p["key"] for p in run["skipped_beyond_the_filter"]], ["13", "12"])
        self.assertEqual([(p["rank"], p["key"]) for p in run["not_skipped"]], [(1, "14"), (3, "11")])

    def test_a_row_with_nothing_evaluated_says_so(self):
        self.write(self.lookups / "trace.json", {"run_id": "lookups", "items": [
            lookup("11", "open", 200, "2026-12-11T14:43:30Z")]})
        page = evalscore.markdown(self.score()).splitlines()
        self.assertIn("| remembered, not in the capture, looked up | 0 | 0 | 0 | 0 | 0 | none evaluated |", page)

    def test_the_page_shows_the_reasons_the_filter_alone_and_the_whole_run(self):
        page = evalscore.markdown(self.score()).splitlines()
        for line in ("The agent's reasons:",
                     "- E01: authorization mismatch (citizen-or-clearance)",
                     "- E04: " + postingchecks.SILENT_NOTE,
                     "The filter alone kept E01, E02, E04, held none for review and rejected E05; not in the capture: "
                     "E03. Labelled skip but kept by the filter: E01, E04. Labelled keep but rejected by the filter: E05.",
                     "## The whole live run",
                     "| Postings | Evaluated | Skipped | Escalated | Deferred | Kept | Skipped ÷ evaluated |",
                     "Target, at least half skipped: met.",
                     "Skipped by a check after the filter kept them or held them for review: 1.",
                     "- greenhouse/alpha 13 ML Engineer: authorization mismatch (citizen-or-clearance)",
                     "Postings in the capture that the agent does not skip, in the filter's rank order:",
                     "| Rank | Posting | Title | Agent verdict | Reasons |",
                     "| 1 | greenhouse/alpha 11 | Machine Learning Engineer | escalate | sponsorship wording is hedged |"):
            with self.subTest(line=line):
                self.assertIn(line, page)

    def test_the_module_runs_as_a_command(self):
        out = self.root / "eval-out"
        done = subprocess.run([sys.executable, "-B", "-m", "jobwatch.evalscore", "--labels", str(self.labels),
                               "--candidates", str(self.candidates), "--capture", str(self.capture), "--audit",
                               str(self.audit), "--lookups", str(self.lookups), "--memory", str(self.memory),
                               "--out", str(out)], capture_output=True, text=True,
                              cwd=Path(__file__).resolve().parent.parent)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((out / "RESULTS.md").exists())


if __name__ == "__main__":
    unittest.main()
