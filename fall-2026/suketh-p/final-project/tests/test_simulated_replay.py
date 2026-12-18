"""The SIMULATED replay fixture: a replay that runs from the public checkout, with no bundle.

The real saved replies are in the evidence bundle, so the public commit alone cannot replay the
real runs. On 2026-12-17 the student asked for a synthetic fixture that shows the replay from the
public checkout. scripts/make_simulated_replay.py makes it: a SIMULATED capture of two boards with
three CONSTRUCTED postings, a sample and a labels file (examples/simulated/), and one run,
runs/simulated-1, read by the real run code with a stand-in for `claude -p` that returns CONSTRUCTED
replies. No model is called and nothing is fetched. These tests check that the committed fixture is
what the script makes, that nothing in it passes for Claude's output, that a replay of it gives the
same decisions without a model call, and that an edited reply changes what the replay decides.
Written by Claude Code on 2026-12-17, before the script existed."""

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fineprint.__main__ import main
from fineprint.tools import CATEGORIES

FOLDER = Path(__file__).resolve().parent.parent
SCRIPT = FOLDER / "scripts" / "make_simulated_replay.py"
FIXTURE = "examples/simulated"
RUN = "runs/simulated-1"
NOT_A_MODEL = "SIMULATED: no model was called"
COMMAND = ["run", "--split", "development", "--run-id", "simulated-replay", "--replay", RUN,
           "--sample", f"{FIXTURE}/sample.json", "--labels", f"{FIXTURE}/labels.tsv"]
PUBLIC_INPUTS = ("persona/alex_background.json", "contract/field-rules.json", "labels/schema.json",
                 "labels/conventions.json")


class NoClaude:
    def send(self, system, user):
        raise AssertionError("a replay makes no model call")


def no_request(url, deadline):
    raise AssertionError(f"a replay sends no request: {url}")


def results(root, run):
    return json.loads((root / run / "results.json").read_text(encoding="utf-8"))


class CommittedFixtureTest(unittest.TestCase):
    def test_the_committed_fixture_is_what_the_script_makes(self):
        done = subprocess.run([sys.executable, "-B", "-I", str(SCRIPT), "--check"], capture_output=True, text=True,
                              timeout=300)
        self.assertEqual((done.returncode, done.stderr), (0, ""), done.stdout)
        self.assertRegex(done.stdout.splitlines()[-1],
                         r"^simulated fixture: (\d+) of \1 files match what the script makes$")

    def test_nothing_in_it_passes_for_claude_s_output(self):
        run = results(FOLDER, RUN)
        self.assertEqual(run["model"], NOT_A_MODEL)
        self.assertTrue(run["cli_version"].startswith("SIMULATED"), run["cli_version"])
        replies = sorted((FOLDER / RUN / "replies").glob("*.json"))
        self.assertEqual([path.name for path in replies], ["S1-t1.json", "S1-t2.json", "S2-t1.json", "S3-t1.json"])
        for path in replies:
            with self.subTest(reply=path.name):
                record = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(record["model"], NOT_A_MODEL)
                self.assertEqual(record["cli_version"], run["cli_version"])
                self.assertEqual(record["command"], ["SIMULATED: no command was run; a stand-in for claude -p answered"])
                envelope = json.loads(record["reply"]["stdout"])
                self.assertIn("SIMULATED", envelope["simulated"])
                self.assertIn("SIMULATED", envelope["result"])
                self.assertIn("Title: SIMULATED", record["user"])
        note = (FOLDER / RUN / "README.md").read_text(encoding="utf-8")
        for words in ("SIMULATED", "no model was called", "not the student's approval"):
            self.assertIn(words, note)


class SimulatedReplayTest(unittest.TestCase):
    """A replay of runs/simulated-1 in a temporary copy of the public files it reads."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "final-project"
        for rel in PUBLIC_INPUTS:
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(FOLDER / rel, self.root / rel)
        shutil.copytree(FOLDER / FIXTURE, self.root / FIXTURE)
        shutil.copytree(FOLDER / RUN, self.root / RUN)

    def replay(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(COMMAND, root=self.root, transport=NoClaude(), get=no_request)
        return code, out.getvalue().splitlines(), err.getvalue()

    def test_the_replay_gives_the_same_decisions_with_no_model_call(self):
        code, out, err = self.replay()
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(out, [
            "run simulated-replay (development, replay): finished: every posting of the split has a result",
            "  postings: 3 in the split: 3 replayed",
            "  decisions: worth a look 1, ruled out 1, needs a person 1",
            "  replay of runs/simulated-1: same decisions: yes",
            "  evidence: runs/simulated-replay/RESULTS.md, runs/simulated-replay/results.json, "
            "runs/simulated-replay/trace.jsonl"])
        original, replayed = results(self.root, RUN), results(self.root, "runs/simulated-replay")
        self.assertEqual(replayed["mode"], "replay")
        self.assertEqual([entry["decision"] for entry in replayed["results"]],
                         [entry["decision"] for entry in original["results"]])
        self.assertEqual({entry["label_id"]: entry["decision"]["outcome"] for entry in replayed["results"]},
                         {"S1": "worth a look", "S2": "ruled out", "S3": "needs a person"})
        self.assertFalse((self.root / "runs" / "simulated-replay" / "replies").exists())
        self.assertFalse((self.root / "state").exists())

    def test_the_posting_read_in_two_turns_is_replayed_turn_by_turn(self):
        self.replay()
        for run in (RUN, "runs/simulated-replay"):
            with self.subTest(run=run):
                first = results(self.root, run)["results"][0]
                self.assertEqual((first["label_id"], first["turns"]), ("S1", 2))
                self.assertIn("quote not found", json.dumps(first["refusals"]))

    def test_an_edited_reply_changes_the_replayed_decision(self):
        path = self.root / RUN / "replies" / "S2-t1.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        envelope = json.loads(record["reply"]["stdout"])
        envelope["result"] = json.dumps({"actions": [{"kind": "abstain", "category": category, "reason": "not stated"}
                                                     for category in CATEGORIES]})
        record["reply"]["stdout"] = json.dumps(envelope)
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        code, out, _ = self.replay()
        self.assertEqual(code, 0, out)
        self.assertIn("  replay of runs/simulated-1: same decisions: no (S2 differ)", out)
        outcomes = {entry["label_id"]: entry["decision"]["outcome"]
                    for entry in results(self.root, "runs/simulated-replay")["results"]}
        self.assertNotEqual(outcomes["S2"], "ruled out")


if __name__ == "__main__":
    unittest.main()
