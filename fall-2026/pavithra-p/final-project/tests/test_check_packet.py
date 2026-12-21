"""Tests for scripts/check_packet.py, written 2026-12-18 before the script existed.

The brief says "A link between documents is a claim." The checker opens every relative link, every
cited test (file::Class::method), every cited commit hash and a list of key numbers, and reports any
that do not hold. These tests use small temporary folders; the last class runs it on this project.
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.helpers import PROJECT


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)


class Links(Base):
    def test_a_missing_relative_link_is_reported_and_a_good_one_is_not(self):
        from scripts import check_packet
        write(self.root, "packet/evidence.md", "[ok](../README.md) and [gone](../evidence/missing.md)\n")
        write(self.root, "README.md", "# x\n")
        problems = check_packet.check_links(self.root)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("evidence/missing.md", problems[0])
        self.assertIn("packet/evidence.md:1", problems[0])

    def test_web_links_anchors_and_line_suffixes_are_handled(self):
        from scripts import check_packet
        write(self.root, "dryrun/gate.py", "x = 1\n")
        write(self.root, "README.md", "[web](https://example.com/a) [top](#top) [mail](mailto:a@b.c) "
                                      "[line](dryrun/gate.py:1) [part](dryrun/gate.py#L1) [dir](dryrun/)\n")
        self.assertEqual(check_packet.check_links(self.root), [])

    def test_links_inside_fenced_code_are_not_checked(self):
        from scripts import check_packet
        write(self.root, "README.md", "```text\n[not a link](nowhere.md)\n```\n")
        self.assertEqual(check_packet.check_links(self.root), [])

    def test_a_link_outside_the_folder_is_checked_when_its_folder_exists(self):
        from scripts import check_packet
        project = self.root / "final-project"
        write(self.root, "final-project-film/PROJECT-BRIEF.md", "# pitch\n")
        write(project, "README.md", "[pitch](../final-project-film/PROJECT-BRIEF.md) "
                                    "[bad](../final-project-film/NOPE.md)\n")
        problems = check_packet.check_links(project)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("NOPE.md", problems[0])

    def test_a_link_outside_the_folder_is_skipped_when_its_folder_is_absent(self):
        """In the Canvas zip only this folder exists, so a link to the pitch folder cannot be opened."""
        from scripts import check_packet
        write(self.root, "README.md", "[pitch](../final-project-film/PROJECT-BRIEF.md)\n")
        self.assertEqual(check_packet.check_links(self.root), [])

    def test_ignored_folders_and_verbatim_files_are_not_scanned(self):
        from scripts import check_packet
        write(self.root, "work/x/notes.md", "[gone](missing.md)\n")
        write(self.root, "state/notes.md", "[gone](missing.md)\n")
        write(self.root, "review/review-2-chatgpt.md", "[gone](missing.md)\n")
        self.assertEqual(check_packet.check_links(self.root), [])


class TestReferences(Base):
    def setUp(self):
        super().setUp()
        write(self.root, "tests/test_alpha.py",
              "import unittest\nclass Gate(unittest.TestCase):\n    def test_one(self):\n        pass\n")

    def test_an_existing_file_class_and_method_pass(self):
        from scripts import check_packet
        write(self.root, "packet/gates.md", "`test_alpha.py::Gate::test_one` and `tests/test_alpha.py::Gate`\n")
        self.assertEqual(check_packet.check_test_refs(self.root), [])

    def test_a_missing_method_class_or_file_is_reported(self):
        from scripts import check_packet
        write(self.root, "packet/gates.md", "`test_alpha.py::Gate::test_two`\n`test_alpha.py::Other`\n"
                                            "`test_beta.py`\n")
        problems = check_packet.check_test_refs(self.root)
        self.assertEqual(len(problems), 3, problems)
        joined = "\n".join(problems)
        for word in ("test_two", "Other", "test_beta.py"):
            self.assertIn(word, joined)


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class Commits(Base):
    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, check=True).stdout

    def test_a_real_commit_passes_and_an_unknown_one_is_reported(self):
        from scripts import check_packet
        self.git("init", "-q")
        write(self.root, "a.txt", "a\n")
        self.git("add", "a.txt")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "a")
        real = self.git("rev-parse", "HEAD").strip()[:8]
        write(self.root, "README.md", f"made in `{real}`, not in `deadbeef`; a SHA-256 `3571bcea…` and a time "
                                      f"`20261218` are not commits\n")
        problems, checked = check_packet.check_commits(self.root)
        self.assertTrue(checked)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("deadbeef", problems[0])

    def test_without_a_git_repository_the_check_is_skipped_not_failed(self):
        from scripts import check_packet
        write(self.root, "README.md", "made in `deadbeef`\n")
        problems, checked = check_packet.check_commits(self.root)
        self.assertFalse(checked)
        self.assertEqual(problems, [])


class Numbers(Base):
    def make_run(self, name, categories, predictions):
        rows = []
        for cat, n in categories.items():
            rows += [{"category": cat, "prediction_match": None} for _ in range(n)]
        right, total = predictions
        for i, r in enumerate(rows[:total]):
            r["prediction_match"] = i < right
        write(self.root, f"evidence/eval/{name}/results.json", json.dumps({"meta": {}, "rows": rows}))

    def test_counts_follow_the_summary_rules(self):
        from scripts import check_packet
        self.make_run("dev-x", {"reached gate, correct": 3, "stopped, not run": 2}, (2, 3))
        rows = json.loads((self.root / "evidence/eval/dev-x/results.json").read_text())["rows"]
        got = check_packet.counts(rows)
        self.assertEqual(got["reached gate, correct"], 3)
        self.assertEqual(got["stopped, not run"], 2)
        self.assertEqual(got["predictions"], (2, 3))

    def test_a_claim_that_matches_its_run_passes_and_a_wrong_one_is_reported(self):
        from scripts import check_packet
        self.make_run("dev-x", {"reached gate, correct": 3, "stopped, not run": 2}, (2, 3))
        write(self.root, "README.md", "3 right; predictions 2 of 3\n")
        good = {"doc": "README.md", "text": "3 right; predictions 2 of 3", "run": "dev-x",
                "expect": {"reached gate, correct": 3, "predictions": (2, 3)}}
        wrong = dict(good, expect={"reached gate, correct": 4})
        self.assertEqual(check_packet.check_claims(self.root, [good]), [])
        problems = check_packet.check_claims(self.root, [wrong])
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("reached gate, correct", problems[0])

    def test_a_claim_whose_text_was_edited_is_reported(self):
        from scripts import check_packet
        self.make_run("dev-x", {"reached gate, correct": 3}, (0, 0))
        write(self.root, "README.md", "three right\n")
        claim = {"doc": "README.md", "text": "3 right", "run": "dev-x", "expect": {"reached gate, correct": 3}}
        problems = check_packet.check_claims(self.root, [claim])
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("text not found", problems[0])

    def test_the_test_count_in_a_document_must_match_the_suite(self):
        from scripts import check_packet
        write(self.root, "tests/__init__.py", "")
        write(self.root, "tests/test_alpha.py", "import unittest\nclass A(unittest.TestCase):\n"
                                                "    def test_1(self): pass\n    def test_2(self): pass\n")
        write(self.root, "README.md", "With Docker running, all 3 tests pass.\n")
        problems = check_packet.check_test_count(self.root, [("README.md", r"all (\d+) tests pass")])
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("2", problems[0])


class ThisProject(unittest.TestCase):
    def test_this_packet_has_no_broken_link_test_reference_or_number(self):
        from scripts import check_packet
        problems = (check_packet.check_links(PROJECT) + check_packet.check_test_refs(PROJECT)
                    + check_packet.check_claims(PROJECT) + check_packet.check_test_count(PROJECT))
        self.assertEqual(problems, [], "\n".join(problems))

    def test_every_cited_commit_exists_when_git_history_is_present(self):
        from scripts import check_packet
        problems, checked = check_packet.check_commits(PROJECT)
        self.assertEqual(problems, [], "\n".join(problems))


if __name__ == "__main__":
    unittest.main()
