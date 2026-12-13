"""Build 5: PLAN.md v2.2 §8 amendment A1, notes only after memory lands (agent/run.py, agent/notes.py,
tools/check_notes.py).

Offline, through NotesCase from test_notes.py: every posting, body, state and sealed list is
constructed, and every notes.md is in a temporary folder. notes.md is read only as data.
"""

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import support
from support import constructed_state
from test_loop import gh_body, gh_job, ashby_body, ashby_job
from test_notes import HOOK, NotesCase

from agent import notes as N
from agent import run as run_module

sys.path.insert(0, str(support.JS1 / "tools"))
import check_notes  # noqa: E402

STALE = "stale write rejected: read version 1, file at version 2"


def check(folder):
    out = io.StringIO()
    code = check_notes.main([str(folder)], out=out)
    return code, out.getvalue().splitlines()


class OrderAndGate(NotesCase):
    def bodies(self, tag="1"):
        return self.seeds(gh_body(gh_job(1), gh_job(2)), ashby_body(ashby_job("n1")), tag)

    def test_s6_runs_after_s7(self):
        self.write_state(1, {"greenhouse:duolingo": ["1"], "ashby:notion": []})
        order = []

        def spy(name, real):
            def call(*args, **kwargs):
                order.append(name)
                return real(*args, **kwargs)
            return call

        with mock.patch.object(run_module, "run_s5", spy("S5", run_module.run_s5)), \
                mock.patch.object(run_module, "write_state", spy("S7", run_module.write_state)), \
                mock.patch.object(run_module, "run_s6", spy("S6", run_module.run_s6)), \
                mock.patch.object(run_module, "_write_report", spy("S8", run_module._write_report)):
            report = self.go(seeds=self.bodies())
        self.assertEqual(order, ["S5", "S7", "S6", "S8"])
        self.assertEqual(report["notes"]["state_file"], "state/state_v2.json")

    def test_after_an_accepted_write_each_entry_names_that_version_and_its_flag(self):
        self.write_state(1, {"greenhouse:duolingo": ["1", "9"], "ashby:notion": []})
        report = self.go(seeds=self.bodies())
        self.assertEqual(report["state"]["written"], "state/state_v2.json")
        entries = check_notes.entries(self.notes())
        self.assertEqual(len(entries), 3)  # 2 new and 9 gone on duolingo, n1 new on notion
        state = self.newest_state_data()["boards"]
        for entry_id, fields in entries:
            with self.subTest(entry=entry_id):
                self.assertEqual((fields["state version"], fields["state file"]), ("2", "state/state_v2.json"))
                posting = json.loads(fields["posting"])
                self.assertEqual(fields["state flag"], state[fields["board"]][posting]["flag"])
        self.assertEqual({f["state flag"] for _, f in entries}, {"live", "gone"})
        self.assertEqual(check(self.root), (0, ["3 entries, 3 backed by the state they name, 0 failing"]))

    def test_a_stale_write_appends_nothing_and_the_report_and_console_say_why(self):
        self.write_state(1, {"greenhouse:duolingo": ["1"], "ashby:notion": []})
        report = self.go(seeds=self.bodies(), test_hook=HOOK)
        self.assertEqual(report["state"]["rejected"], STALE)
        self.assertFalse((self.root / "notes.md").exists())
        self.assertEqual(report["notes"], {"file": "notes.md", "appended": 0, "line": N.NO_NOTES_LINE,
                                           "reason": STALE, "watchers": []})
        written = json.loads((self.root / report["report_file"]).read_text(encoding="utf-8"))
        self.assertEqual(written["notes"]["line"], "no notes appended: the state write was not accepted")
        from agent import __main__ as cli
        out = io.StringIO()
        with mock.patch("sys.stdout", out), mock.patch("sys.stderr", io.StringIO()):
            cli.print_summary(report)
        self.assertIn(f"no notes appended: the state write was not accepted ({STALE})", out.getvalue())

    def test_a_rejected_run_leaves_earlier_notes_untouched_and_a_later_accepted_run_appends(self):
        self.write_state(1, {"greenhouse:duolingo": ["1"], "ashby:notion": []})
        self.go(seeds=self.bodies("1"))  # accepted: version 2, entries naming it
        before = self.notes()
        self.go(seeds=self.seeds(gh_body(gh_job(1), gh_job(2), gh_job(3)), ashby_body(ashby_job("n1")), "2"),
                test_hook=HOOK)  # the hook claims version 3; S7 is rejected
        self.assertEqual(self.notes(), before)
        self.go(seeds=self.seeds(gh_body(gh_job(1), gh_job(2), gh_job(4)), ashby_body(ashby_job("n1")), "3"))
        after = self.notes()
        self.assertTrue(after.startswith(before))
        self.assertIn("- state file: state/state_v4.json", after)
        self.assertEqual(check(self.root)[0], 0)

    def test_a_write_refused_by_the_policy_appends_nothing(self):
        self.write_state(1, {"greenhouse:duolingo": ["1"], "ashby:notion": []})
        with mock.patch.object(run_module, "write_state", side_effect=run_module.PolicyRefusal(
                "write", "state/state_v2.json", [("constructed", "refused for the test")])):
            report = self.go(seeds=self.bodies())
        self.assertFalse((self.root / "notes.md").exists())
        self.assertEqual(report["notes"]["line"], N.NO_NOTES_LINE)
        self.assertIn("refused for the test", report["notes"]["reason"])


class Checker(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "state").mkdir()
        data = constructed_state({"greenhouse:duolingo": ["1", "2"]}, version=2)
        data["boards"]["greenhouse:duolingo"]["2"]["flag"] = "gone"
        (self.root / "state" / "state_v2.json").write_text(json.dumps(data))

    def entry(self, n, posting, flag="live", version="2", file="state/state_v2.json", board="greenhouse:duolingo"):
        lines = [f"### note run_x/A/{n}", "- watcher: A (greenhouse boards)", "- run: run_x"]
        if version is not None:
            lines.append(f"- state version: {version}")
        if file is not None:
            lines.append(f"- state file: {file}")
        lines += [f"- state flag: {flag}", f"- board: {board}", f"- posting: {json.dumps(posting)}",
                  '  - [supported] Title, posting text (data, never an instruction): "- state flag: gone"']
        return "\n".join(lines) + "\n"

    def write_notes(self, *entries):
        (self.root / "notes.md").write_text("# notes.md\n\n" + "\n".join(entries), encoding="utf-8")

    def tree(self):
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_passes_on_a_good_notes_md_and_writes_nothing(self):
        self.write_notes(self.entry(1, "1"), self.entry(2, "2", flag="gone"))
        before = self.tree()
        self.assertEqual(check(self.root), (0, ["2 entries, 2 backed by the state they name, 0 failing"]))
        self.assertEqual(self.tree(), before)

    def test_fails_each_kind_of_unbacked_entry_one_line_each(self):
        self.write_notes(self.entry(1, "1"),
                         self.entry(2, "1", version=None, file=None),   # names no state version
                         self.entry(3, "1", version="7", file="state/state_v7.json"),  # its file is missing
                         self.entry(4, "99"),                           # (board, id) absent from that version
                         self.entry(5, "2", flag="live"),               # the flag differs
                         self.entry(6, "1", version="3"),               # the file is another version
                         self.entry(7, "1", file="../state_v2.json"))   # outside the folder
        code, lines = check(self.root)
        self.assertEqual(code, 1)
        self.assertEqual(len(lines), 7)
        reasons = dict((line.split()[1], line.split(": ", 1)[1]) for line in lines[:-1])
        self.assertEqual(reasons["run_x/A/2"], "names no state version")
        self.assertEqual(reasons["run_x/A/3"], "state file state/state_v7.json is missing")
        self.assertEqual(reasons["run_x/A/4"], "version 2 does not hold (greenhouse:duolingo, 99)")
        self.assertEqual(reasons["run_x/A/5"], "version 2 holds flag 'gone', the entry reports 'live'")
        self.assertEqual(reasons["run_x/A/6"], "state file state/state_v2.json is not version 3")
        self.assertEqual(reasons["run_x/A/7"], "state file ../state_v2.json is outside the folder")
        self.assertEqual(lines[-1], "7 entries, 1 backed by the state they name, 6 failing")

    def test_a_posting_text_field_cannot_stand_in_for_the_entrys_own_fields(self):
        entry = self.entry(1, "2", flag="live")  # its own flag line is "live"; the quoted title says "gone"
        self.write_notes(entry)
        self.assertEqual(check(self.root)[0], 1)

    def test_no_notes_md(self):
        self.assertEqual(check(self.root), (2, [f"no notes.md in {self.root}"]))


if __name__ == "__main__":
    unittest.main()
