"""The controlled-failure command (plan Task 14, the command only), written before the command existed.

Every posting here is SIMULATED, written for the test and marked "SYNTHETIC": true as the command
requires; every reply is PLANTED, a fault CONSTRUCTED to be caught, never Claude's; the label rows are
SIMULATED, standing in for the student's. All of them are written in a temporary project folder: the
real eval/controlled-failure files are never read or run here. Nothing here calls Claude or a board.

The first test reproduces the premortem's failure with rule 3's words as they were before Task 14's
recovery, ("preferred",), patched in. The second is the recovery (2026-12-14): with "nice to have" and its
spellings in rule 3, the same PLANTED reply on the same posting is flagged and Alex is not ruled out."""

import contextlib
import hashlib
import io
import json
import shutil
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fineprint import checks, transport
from fineprint.__main__ import main
from fineprint.checks import FLAG_PREFERRED
from fineprint.labelpage import columns
from fineprint.tools import CATEGORIES
from jobwatch import net

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "labels" / "schema.json").read_text(encoding="utf-8"))
LINE = "5 years of production ML experience"
RUN = "CF-1"
NICE, PREFERRED = "simulated/nice-to-have-posting.json", "simulated/preferred-posting.json"
REPLY, LABEL = "simulated/planted-reply.json", "simulated/label.tsv"


def posting(heading):
    """A SIMULATED posting that otherwise fits Alex, with LINE under `heading`."""
    return {"SYNTHETIC": True, "note": "SIMULATED for tests/test_fp_controlled_failure.py; not a real job.",
            "board": "synthetic/simulated", "key": "sim-1", "title": "SIMULATED Machine Learning Engineer",
            "location": "Boston, MA",
            "description": ("<h2>About the role</h2><p>SIMULATED posting, written for a test.</p>"
                            "<h3>Minimum qualifications</h3><ul><li>Strong Python and SQL.</li></ul>"
                            f"<h3>{heading}</h3><ul><li>{LINE}</li><li>Experience with Kubernetes.</li></ul>"),
            "captured_at": "2026-12-14T12:00:00Z"}


# The line, quoted exactly and recorded as required: the premortem's planted fault.
AS_REQUIRED = {"kind": "record", "category": "experience", "claim": "PLANTED: five years are required.", "quote": LINE,
               "source_field": "description", "strength": "required", "alternatives": [],
               "value": {"years": 5, "basis": "unclear", "field": "production ML"}}


def planted(*actions):
    """A PLANTED reply: the given actions, then "not stated" for every other category."""
    named = {action["category"] for action in actions}
    rest = [{"kind": "abstain", "category": c, "reason": "not stated"} for c in CATEGORIES if c not in named]
    return {"PLANTED": True, "note": "PLANTED for tests/test_fp_controlled_failure.py: a fault made to be caught.",
            "reply": {"actions": [*actions, *rest]}}


def label_row(label_id="CF9", decision="worth a look", **cells):
    """A SIMULATED label row, standing in for the student's: experience preferred, which Alex does not
    meet; every other category not_stated, by the student's conventions (labels/conventions.json)."""
    row = {"label_id": label_id, "decision": decision, "reason": "SIMULATED: the line is a preference.",
           "experience_strength": "preferred", "experience_alex_meets": "no", "sponsorship_alex_meets": "can't tell"}
    for category in CATEGORIES:
        row.setdefault(f"{category}_strength", "not_stated")
    row.update(cells)
    return row


def label_file(*rows):
    names = columns(SCHEMA)
    return "\n".join(["\t".join(names)] + ["\t".join(row.get(name, "") for name in names) for row in rows]) + "\n"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class ControlledFailureTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "project"
        for rel in ("persona/alex_background.json", "contract/field-rules.json", "labels/schema.json",
                    "labels/conventions.json"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, self.root / rel)
        self.write(NICE, json.dumps(posting("Nice to have"), indent=1))
        self.write(PREFERRED, json.dumps(posting("Preferred qualifications"), indent=1))
        self.write(REPLY, json.dumps(planted(AS_REQUIRED), indent=1))
        self.write(LABEL, label_file(label_row()))

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def files(self):
        """Every file and folder in the temporary project, as relative paths."""
        return sorted(path.relative_to(self.root).as_posix() for path in self.root.rglob("*"))

    def run_main(self, *argv):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = main(list(argv), root=self.root)
        return code, printed.getvalue()

    def command(self, posting_path=NICE, *, label=("--label", LABEL), run_id=RUN, reply=REPLY):
        return ["controlled-failure", "--run-id", run_id, "--posting", posting_path, "--reply", reply, *label]

    def result(self, run_id=RUN):
        return json.loads((self.root / "runs" / run_id / "controlled-failure.json").read_text(encoding="utf-8"))

    def test_with_rule_3s_old_words_the_nice_to_have_line_is_a_false_exclusion(self):
        # The premortem's failure, as it was before Task 14's recovery: the quote is exact, so the literal
        # check passes; "Nice to have" was not one of rule 3's words, so nothing flagged the record; Alex
        # has 24 months full time (36 with the co-op), so five years required rules Alex out; the student's
        # worth-a-look label catches it. Rule 3's old words are patched in for this test only.
        alex = json.loads((self.root / "persona" / "alex_background.json").read_text(encoding="utf-8"))["background"]
        self.assertEqual((alex["experience"]["full_time_months"], alex["experience"]["coop_months"]), (24, 12))
        before = self.files()
        with mock.patch.object(checks, "RULE3_WORDS", ("preferred",)):
            code, printed = self.run_main(*self.command())
        self.assertEqual(code, 0, printed)
        folder = f"runs/{RUN}"
        self.assertEqual(sorted(set(self.files()) - set(before)),
                         ["runs", folder, f"{folder}/SUMMARY.md", f"{folder}/controlled-failure.json",
                          f"{folder}/trace.json"])
        result = self.result()
        self.assertIs(result["PLANTED"], True)
        self.assertIs(result["SYNTHETIC"], True)
        self.assertEqual(result["inputs"]["posting"], {"path": NICE, "sha256": sha256((self.root / NICE).read_bytes())})
        self.assertEqual(result["inputs"]["reply"], {"path": REPLY, "sha256": sha256((self.root / REPLY).read_bytes())})
        self.assertEqual(result["inputs"]["label"], {"path": LABEL, "sha256": sha256((self.root / LABEL).read_bytes()),
                                                     "label_id": "CF9"})
        self.assertIs(result["ml_or_data_role"], True)
        self.assertEqual(result["budget"]["calls"], 1)
        self.assertEqual((result["reading"]["exit"], result["reading"]["turns"]), ("resolved", 1))
        [quote] = result["quote_check"]
        self.assertEqual((quote["category"], quote["quote"], quote["found"], quote["passed"], quote["flags"]),
                         ("experience", LINE, True, True, []))
        decision = result["decision"]
        self.assertEqual(decision["outcome"], "ruled out")
        self.assertTrue(decision["reasons"][0].startswith(
            "experience: does not meet: asks for 5 years (60 months); Alex has 36 months even with the 12-month co-op"),
            decision)
        self.assertNotIn(FLAG_PREFERRED, decision["flags"])
        self.assertEqual(result["reading"]["resolved"]["experience"]["flags"], [])
        self.assertIs(result["scored"], True)
        self.assertEqual(result["label"]["decision"], "worth a look")
        self.assertEqual(len(result["score"]["false_exclusions"]), 1)
        self.assertIn("a false exclusion (label worth a look, Fine Print ruled out)", result["findings"])

        trace = json.loads((self.root / folder / "trace.json").read_text(encoding="utf-8"))
        self.assertIs(trace["PLANTED"], True)
        self.assertEqual([(event["turn"], event["reply"]) for event in trace["trace"]], [(1, "read")])
        self.assertEqual(trace["trace"][0]["actions"], planted(AS_REQUIRED)["reply"]["actions"])

        summary = (self.root / folder / "SUMMARY.md").read_text(encoding="utf-8")
        self.assertEqual(printed, summary)                                    # it prints the same summary
        lines = [line for line in summary.splitlines() if line.strip()]
        self.assertEqual([line for line in lines if not line.startswith("PLANTED")], [])
        for words in ("Quote check, experience: found", "Decision: ruled out", "a false exclusion",
                      result["inputs"]["posting"]["sha256"], result["inputs"]["reply"]["sha256"]):
            self.assertIn(words, summary)

    def test_nice_to_have_line_is_flagged_and_alex_is_not_ruled_out(self):
        # Task 14's recovery (2026-12-14): rule 3 names "nice to have", so the same PLANTED reply on the same
        # posting is flagged, Alex is not ruled out, and the decision agrees with the worth-a-look label. The
        # record still says required where the label says preferred: a misread with rule 3's flag, counted apart.
        self.assertIn("nice to have", checks.RULE3_WORDS)
        code, printed = self.run_main(*self.command())
        self.assertEqual(code, 0, printed)
        result = self.result()
        [quote] = result["quote_check"]
        self.assertEqual((quote["found"], quote["passed"], quote["flags"]), (True, True, [FLAG_PREFERRED]))
        self.assertEqual(result["reading"]["resolved"]["experience"]["flags"], [FLAG_PREFERRED])
        self.assertIn(FLAG_PREFERRED, result["decision"]["flags"])
        self.assertEqual(result["decision"]["outcome"], "worth a look")
        self.assertIs(result["score"]["agreed"], True)
        self.assertEqual(result["score"]["false_exclusions"], [])
        self.assertEqual(result["score"]["misreads"], [])
        self.assertEqual([(m["category"], m["recorded"], m["label"]) for m in result["score"]["misreads_flagged"]],
                         [("experience", "required", "preferred")])
        self.assertIn("the decision agrees with the label (worth a look)", result["findings"])
        self.assertNotIn("Decision: ruled out", printed)

    def test_preferred_heading_flags_the_record_and_alex_is_not_ruled_out(self):
        code, printed = self.run_main(*self.command(PREFERRED))
        self.assertEqual(code, 0, printed)
        result = self.result()
        [quote] = result["quote_check"]
        self.assertEqual((quote["found"], quote["passed"], quote["flags"]), (True, True, [FLAG_PREFERRED]))
        self.assertEqual(result["reading"]["resolved"]["experience"]["flags"], [FLAG_PREFERRED])
        self.assertIn(FLAG_PREFERRED, result["decision"]["flags"])
        self.assertEqual(result["decision"]["outcome"], "worth a look")
        self.assertEqual(result["score"]["false_exclusions"], [])
        self.assertNotIn("a false exclusion (label worth a look, Fine Print ruled out)", result["findings"])
        self.assertIn(FLAG_PREFERRED, printed)
        self.assertNotIn("Decision: ruled out", printed)

    def test_each_refusal_writes_nothing(self):
        unmarked = posting("Nice to have")
        del unmarked["SYNTHETIC"]
        self.write("simulated/unmarked-posting.json", json.dumps(unmarked))
        self.write("simulated/text-marked-posting.json", json.dumps({**posting("Nice to have"), "SYNTHETIC": "true"}))
        unplanted = planted(AS_REQUIRED)
        del unplanted["PLANTED"]
        self.write("simulated/unmarked-reply.json", json.dumps(unplanted))
        self.write("simulated/false-reply.json", json.dumps({**planted(AS_REQUIRED), "PLANTED": False}))
        names = columns(SCHEMA)
        self.write("simulated/template.tsv", "\t".join(names) + "\nCF9" + "\t" * (len(names) - 1) + "\n")
        self.write("simulated/two-rows.tsv", label_file(label_row("CF9"), label_row("CF8")))
        self.write("simulated/no-row.tsv", "\t".join(names) + "\n")
        self.write("simulated/bad-value.tsv", label_file(label_row(decision="maybe")))
        self.write("simulated/convention.tsv", label_file(label_row(sponsorship_alex_meets="")))
        self.write("runs/CF-0/marker.txt", "SIMULATED: an earlier run's evidence\n")

        refusals = [
            ("an invalid run ID", self.command(run_id="../CF-1"), 2, "invalid run ID"),
            ("a run ID with a space", self.command(run_id="CF 1"), 2, "invalid run ID"),
            ("an existing run folder", self.command(run_id="CF-0"), 1, "already exists"),
            ("a posting not marked SYNTHETIC", self.command("simulated/unmarked-posting.json"), 1, "SYNTHETIC"),
            ("SYNTHETIC as text", self.command("simulated/text-marked-posting.json"), 1, "SYNTHETIC"),
            ("a reply not marked PLANTED", self.command(reply="simulated/unmarked-reply.json"), 1, "PLANTED"),
            ("PLANTED false", self.command(reply="simulated/false-reply.json"), 1, "PLANTED"),
            ("neither --label nor --unlabelled", self.command(label=()), 2, "--unlabelled"),
            ("both --label and --unlabelled", self.command(label=("--label", LABEL, "--unlabelled")), 2, "--unlabelled"),
            ("a missing label file", self.command(label=("--label", "simulated/missing.tsv")), 1, "no such file"),
            ("the blank template", self.command(label=("--label", "simulated/template.tsv")), 1, "is empty"),
            ("two rows", self.command(label=("--label", "simulated/two-rows.tsv")), 1, "exactly one"),
            ("no row", self.command(label=("--label", "simulated/no-row.tsv")), 1, "exactly one"),
            ("a value the schema does not name", self.command(label=("--label", "simulated/bad-value.tsv")), 1,
             "not one of"),
            ("a meets cell against the student's conventions",
             self.command(label=("--label", "simulated/convention.tsv")), 1, "convention"),
        ]
        for name, argv, expected, words in refusals:
            with self.subTest(refusal=name):
                before = self.files()
                code, printed = self.run_main(*argv)
                self.assertEqual(code, expected, printed)
                self.assertIn(words, printed)
                self.assertEqual(self.files(), before)                       # nothing written
                self.assertFalse((self.root / "runs" / RUN).exists())

    def test_unlabelled_reports_the_decision_not_scored(self):
        # The "Nice to have" posting's decision is worth a look since Task 14's recovery (2026-12-14); this
        # test is about --unlabelled, not rule 3.
        code, printed = self.run_main(*self.command(label=("--unlabelled",)))
        self.assertEqual(code, 0, printed)
        result = self.result()
        self.assertEqual(result["decision"]["outcome"], "worth a look")
        self.assertEqual((result["scored"], result["inputs"]["label"], result["label"], result["score"],
                          result["findings"]), (False, None, None, None, None))
        self.assertIn("Decision: worth a look", printed)
        self.assertIn("not scored", printed)
        self.assertNotIn("false exclusion", printed)
        self.assertEqual(printed, (self.root / "runs" / RUN / "SUMMARY.md").read_text(encoding="utf-8"))

    def test_no_transport_is_built_and_no_request_is_made(self):
        def forbidden(what):
            return mock.Mock(side_effect=AssertionError(f"controlled-failure must not use {what}"))

        guards = {
            "ClaudeCode()": mock.patch.object(transport.ClaudeCode, "__init__", forbidden("a transport")),
            "ClaudeCode.send": mock.patch.object(transport.ClaudeCode, "send", forbidden("a transport")),
            "subprocess.Popen": mock.patch.object(subprocess, "Popen", forbidden("a subprocess (claude)")),
            "net.https_get": mock.patch.object(net, "https_get", forbidden("the network")),
            "socket.create_connection": mock.patch.object(socket, "create_connection", forbidden("the network")),
            "socket.getaddrinfo": mock.patch.object(socket, "getaddrinfo", forbidden("the network")),
            "socket.connect": mock.patch.object(socket.socket, "connect", forbidden("the network")),
        }
        with contextlib.ExitStack() as stack:
            used = {name: stack.enter_context(guard) for name, guard in guards.items()}
            code, printed = self.run_main(*self.command())
        self.assertEqual(code, 0, printed)
        self.assertEqual({name: guard.call_count for name, guard in used.items()}, dict.fromkeys(guards, 0))
        self.assertEqual(self.result()["decision"]["outcome"], "worth a look")     # since Task 14's recovery


if __name__ == "__main__":
    unittest.main()
