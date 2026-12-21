"""The seen-postings list (DESIGN.md 5.2, 'Exposure rule'; plan Task 5), written before
fineprint/exposure.py existed.

Every document, key and capture here is CONSTRUCTED: the numbers and UUIDs are made up, the
folders stand in for `git archive` extractions of the JS3 to JS5 folders, and the capture comes
from the capture command with a fake transport (tests/fakes.py), so nothing is sent."""

import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from fineprint.__main__ import main
from fineprint.boards import Board
from fineprint.collect import collect
from fineprint.exposure import seen
from fineprint.policy import NetworkApproval
from tests.fakes import (ANTHROPIC_URL, LINEAR_URL, FakeClock, FakeTransport, Project, Reply, ashby, ashby_job,
                         ashby_url_key, gh_job, greenhouse)

GH = "greenhouse/acme"
UUID = "6f1e2d3c-4b5a-4c6d-8e7f-0a1b2c3d4e5f"
OTHER_UUID = "0b9a8c7d-6e5f-4a3b-9c2d-1e0f9a8b7c6d"
ASHBY_KEY = f"https://jobs.ashbyhq.com/acme/{UUID}"


def write_folder(folder, files):
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return folder


class SeenTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()

    def folder(self, label, files):
        return write_folder(self.base / label, files)

    def test_md_html_tsv_count_json_does_not(self):
        line = "Posting 4012345 was kept, and 4012345 again.\n"
        js4 = self.folder("js4", {"a.md": line, "b.html": f"<td>{line}</td>\n", "c.tsv": "4012345\tkept\n",
                                  "deeper/g.md": line, "d.json": json.dumps({"key": "4012345"}),
                                  "audit.jsonl": '{"key": "4012345"}\n', "e.txt": line, "f.py": "KEY = 4012345\n"})
        self.assertEqual(seen({"js4": js4}, {(GH, "4012345")}),
                         {(GH, "4012345"): ["js4/a.md", "js4/b.html", "js4/c.tsv", "js4/deeper/g.md"]})

        machine_only = self.folder("js5", {"d.json": json.dumps({"key": "4012345"}), "audit.jsonl": "4012345\n"})
        self.assertEqual(seen({"js5": machine_only}, {(GH, "4012345")}), {})

    def test_key_inside_longer_number_not_seen(self):
        js5 = self.folder("js5", {"longer.md": "Postings 91234567890, 1234567890 and 0123456789.\n"})
        self.assertEqual(seen({"js5": js5}, {(GH, "123456789")}), {})

        self.folder("js5", {"whole.md": "Posting (123456789) was read.\n"})
        self.assertEqual(seen({"js5": js5}, {(GH, "123456789")}), {(GH, "123456789"): ["js5/whole.md"]})

    def test_ashby_uuid_match(self):
        js3 = self.folder("js3", {"url.md": f"See {ASHBY_KEY} for the posting.\n",
                                  "uuid.html": f"<td>{UUID}</td>\n",
                                  "board.md": "See https://jobs.ashbyhq.com/acme/ for the board.\n"})
        other_key = f"https://jobs.ashbyhq.com/acme/{OTHER_UUID}"
        self.assertEqual(seen({"js3": js3}, {("ashby/acme", ASHBY_KEY), ("ashby/acme", other_key)}),
                         {("ashby/acme", ASHBY_KEY): ["js3/url.md", "js3/uuid.html"]})

    def test_ashby_uuid_anywhere_in_the_key(self):
        # Added after the review of 293bfeaa (Minor 6): a key whose UUID is not its last path part.
        keys = {("ashby/acme", f"https://jobs.ashbyhq.com/acme/{UUID}?utm_source=board"),
                ("ashby/acme", f"https://jobs.ashbyhq.com/acme/{OTHER_UUID}/application")}
        js3 = self.folder("js3", {"a.md": f"Seen: {UUID.upper()} and {OTHER_UUID}.\n"})
        self.assertEqual(sorted(seen({"js3": js3}, keys)), sorted(keys))

    def test_same_key_two_boards(self):
        # Claude Code's call: a bare number cannot say which board it meant, so it marks every
        # board's posting with that key, each listed as its own (board, key).
        js4 = self.folder("js4", {"a.md": "Posting 5550001 was kept.\n"})
        js5 = self.folder("js5", {"b.md": "Posting 5550001 again.\n"})
        keys = {("greenhouse/acme", "5550001"), ("greenhouse/globex", "5550001"), ("greenhouse/acme", "5550002")}
        self.assertEqual(seen({"js4": js4, "js5": js5}, keys),
                         {("greenhouse/acme", "5550001"): ["js4/a.md", "js5/b.md"],
                          ("greenhouse/globex", "5550001"): ["js4/a.md", "js5/b.md"]})


class CommandLineTest(unittest.TestCase):
    """python3 -B -m fineprint exposure, on a capture made with a fake transport."""

    def setUp(self):
        self.project = Project()
        self.addCleanup(self.project.cleanup)
        self.root = self.project.root
        clock = FakeClock()
        script = {ANTHROPIC_URL: Reply(body=greenhouse(gh_job(4012345, "ML Engineer"), gh_job(4012346))),
                  LINEAR_URL: Reply(body=ashby(ashby_job(UUID)))}
        result = collect("R1", [Board("greenhouse", "anthropic"), Board("ashby", "linear")], self.root,
                         NetworkApproval.parse("R1:2"), get=FakeTransport(clock, script), clock=clock,
                         sleep=clock.advance, wall=lambda: "2026-12-13T15:00:00Z")
        self.assertEqual(result["exit"], "finished")
        self.js3 = write_folder(self.project.base / "extracted-js3", {
            "a.md": "Kept: 4012345.\n", "b.md": f"Linear posting {UUID}.\n", "trace.json": "4012346\n"})

    def run_main(self, *argv):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = main(list(argv), root=self.root)
        return code, printed.getvalue()

    def test_command_writes_the_seen_list(self):
        argv = ("exposure", "--capture", "runs/R1", "--folder", f"js3={self.js3}", "--commit", "js3=ae850602",
                "--out", "eval/seen-keys.json")
        code, printed = self.run_main(*argv)
        self.assertEqual(code, 0, printed)
        text = (self.root / "eval" / "seen-keys.json").read_text(encoding="utf-8")
        data = json.loads(text)
        self.assertEqual(data["capture"], "runs/R1")
        self.assertEqual(data["postings_in_capture"], 3)
        self.assertEqual(data["folders"], [{"label": "js3", "commit": "ae850602", "documents": 2}])
        self.assertEqual(data["seen"], [
            {"board": "ashby/linear", "key": ashby_url_key(UUID), "documents": ["js3/b.md"]},
            {"board": "greenhouse/anthropic", "key": "4012345", "documents": ["js3/a.md"]},
        ])
        self.assertNotIn(str(self.project.base), text)        # local paths are not recorded

        code, printed = self.run_main(*argv)                  # an existing list is never replaced
        self.assertEqual(code, 1)
        self.assertIn("eval/seen-keys.json already exists", printed)

    def test_command_records_the_capture_trace_sha256(self):
        # Added after the review of 293bfeaa (Minor 5): the list is tied to its capture by content.
        code, printed = self.run_main("exposure", "--capture", "runs/R1", "--folder", f"js3={self.js3}",
                                      "--commit", "js3=ae850602", "--out", "eval/seen-keys.json")
        self.assertEqual(code, 0, printed)
        data = json.loads((self.root / "eval" / "seen-keys.json").read_text(encoding="utf-8"))
        trace = (self.root / "runs" / "R1" / "trace.json").read_bytes()
        self.assertEqual(data["capture_trace_sha256"], hashlib.sha256(trace).hexdigest())

    def test_every_folder_needs_its_commit(self):
        code, printed = self.run_main("exposure", "--capture", "runs/R1", "--folder", f"js3={self.js3}",
                                      "--out", "eval/seen-keys.json")
        self.assertEqual(code, 2)
        self.assertIn("js3", printed)
        self.assertFalse((self.root / "eval").exists())

    def test_a_capture_without_its_raw_answers_is_refused_and_nothing_is_written(self):
        # Added by Claude Code on 2026-12-17: the public commit leaves the raw answers out (they are in
        # the evidence bundle), so without them the command stops with a message, as sample does.
        for raw in (self.root / "runs" / "R1" / "raw").iterdir():
            raw.unlink()
        code, printed = self.run_main("exposure", "--capture", "runs/R1", "--folder", f"js3={self.js3}",
                                      "--commit", "js3=ae850602", "--out", "eval/seen-keys.json")
        self.assertEqual(code, 1)
        self.assertIn("an input could not be read", printed)
        self.assertNotIn("Traceback", printed)
        self.assertFalse((self.root / "eval" / "seen-keys.json").exists())


if __name__ == "__main__":
    unittest.main()
