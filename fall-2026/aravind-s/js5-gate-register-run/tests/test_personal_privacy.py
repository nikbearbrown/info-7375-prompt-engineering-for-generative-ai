"""PERSONAL.md, Privacy: real data stays in the private folder, and a fresh clone provably holds none of it.

What runs everywhere (a fresh clone, the Canvas zip, a mutant copy):
- the private folder is refused inside the repo, around the repo, through a symlink into the repo, and inside any
  git work tree; it is never read without --private-dir;
- no file in the repo holds the marker every private output carries (saved .gz answers are read uncompressed);
- the course's commands refuse a private profile, private mode refuses the fictional persona, and a profile with
  contact fields is refused without printing them;
- the private-mode package cannot reach the network or start a program.
What runs only where the private folder exists (JOB_AGENT_PRIVATE_DIR names it, on the author's Mac): the deep
scan (leaks.py), which also proves no file is a copy of a private file and none holds a private posting link.
Elsewhere that test is skipped and says why.
"""

import ast
import gzip
import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from job_agent import __main__ as cli
from job_agent import resume
from job_agent.errors import Refused
from job_agent.personal import leaks, privacy
from job_agent.personal import profile as profile_mod

from .personal_helpers import PROFILE, PrivateWorkspace
from .test_network_door import NETWORK, STARTS_PROGRAMS, imports, matches
from .test_privacy import repo_files

REPO = Path(__file__).resolve().parent.parent
PERSONAL = REPO / "job_agent" / "personal"


class PrivateFolderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp)

    def refused(self, path, why, **kwargs):
        with self.assertRaises(Refused) as caught:
            privacy.open_private_dir(path, **kwargs)
        self.assertIn(why, str(caught.exception))

    def test_there_is_no_default_folder(self):
        self.refused(None, "needs --private-dir")
        self.refused("  ", "needs --private-dir")

    def test_a_relative_path_is_refused(self):
        self.refused("job-agent-private", "absolute path")

    def test_inside_or_around_the_repo_is_refused(self):
        self.refused(REPO / "tests", "inside this repo")
        self.refused(REPO, "inside this repo")
        self.refused(REPO.parent, "this repo is inside the private folder")

    def test_a_symlink_into_the_repo_is_refused(self):
        link = self.tmp / "looks-private"
        link.symlink_to(REPO / "tests", target_is_directory=True)
        self.refused(link, "inside this repo")

    def test_a_folder_inside_a_git_work_tree_is_refused(self):
        (self.tmp / "work" / ".git").mkdir(parents=True)
        (self.tmp / "work" / "private").mkdir()
        self.refused(self.tmp / "work" / "private", "git work tree")

    def test_a_missing_folder_is_refused_unless_it_is_created_on_purpose(self):
        self.refused(self.tmp / "missing", "does not exist")
        created = privacy.open_private_dir(self.tmp / "made", create=True)
        self.assertTrue(created.root.is_dir())

    def test_a_private_run_may_write_only_runs_and_state(self):
        files = privacy.open_private_dir(self.tmp).files()
        for path in (self.tmp / "runs" / "x", self.tmp / "state" / "a.json"):
            files.check_write(path)
        for path in (self.tmp / "profile.json", self.tmp / "boards.json", REPO / "runs" / "x", self.tmp / "imports"):
            with self.subTest(path=str(path)), self.assertRaises(Refused):
                files.check_write(path)


class MarkerTest(unittest.TestCase):
    def test_no_file_in_the_repo_holds_the_private_marker(self):
        found = []
        for path in repo_files():
            try:
                raw = path.read_bytes()
                text = (gzip.decompress(raw) if path.suffix == ".gz" else raw).decode("utf-8")
            except (UnicodeDecodeError, OSError, EOFError):
                continue
            if privacy.MARKER in text:
                found.append(str(path.relative_to(REPO)))
        self.assertEqual(found, [], "files holding the private marker: " + ", ".join(found))

    def test_the_marker_is_never_written_whole_in_the_source(self):
        source = (PERSONAL / "privacy.py").read_text(encoding="utf-8")
        self.assertNotIn(privacy.MARKER, source)

    def test_the_scan_catches_a_copy_the_marker_and_a_private_link(self):
        space = PrivateWorkspace()
        self.addCleanup(space.cleanup)
        link = "https://jobs.ashbyhq.com/example/0f0e0d0c-0b0a-4909-8807-060504030201"
        (space.root / "imports" / "2026-11-20T000000Z-applications.json").write_text(
            json.dumps({"_private": privacy.MARKER, "applied": [{"link": link}]}), encoding="utf-8")
        fake_repo = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, fake_repo)
        shutil.copy(space.root / "profile.json", fake_repo / "copied.json")
        (fake_repo / "notes.md").write_text(f"pasted: {link}\n", encoding="utf-8")
        (fake_repo / "runs").mkdir()
        (fake_repo / "runs" / "answer.json.gz").write_bytes(gzip.compress(f"{privacy.MARKER}".encode("utf-8")))
        problems = leaks.scan(fake_repo, space.private)
        self.assertEqual(problems, ["copied.json: a copy of a file in the private folder",
                                    "notes.md: holds a posting link from the private folder",
                                    "runs/answer.json.gz: holds the private marker"])
        self.assertFalse(any(link in p for p in problems))  # names files and kinds, never values

    def test_a_link_the_course_answers_hold_is_public_course_data(self):
        space = PrivateWorkspace()
        self.addCleanup(space.cleanup)
        link = "https://jobs.ashbyhq.com/openai/11111111-2222-4333-8444-555555555555"
        (space.root / "imports" / "x-applications.json").write_text(json.dumps({"applied": [{"link": link}]}),
                                                                     encoding="utf-8")
        fake_repo = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, fake_repo)
        (fake_repo / "runs").mkdir()
        (fake_repo / "runs" / "answer.json").write_text(json.dumps({"jobUrl": link}), encoding="utf-8")
        (fake_repo / "REVIEW.md").write_text(f"The course quotes {link}.\n", encoding="utf-8")
        self.assertEqual(leaks.scan(fake_repo, space.private), [])

    @unittest.skipUnless(os.environ.get("JOB_AGENT_PRIVATE_DIR"),
                         "the deep scan needs the private folder: set JOB_AGENT_PRIVATE_DIR (on the author's Mac only)")
    def test_the_repo_holds_none_of_the_real_private_folder(self):
        folder = privacy.open_private_dir(os.environ["JOB_AGENT_PRIVATE_DIR"])
        self.assertEqual(leaks.scan(REPO, folder), [])


class ProfileBoundaryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def write(self, data):
        path = self.tmp / "profile.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_the_course_refuses_a_private_profile(self):
        path = self.write(PROFILE)
        with self.assertRaises(Refused):
            resume.load(path)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["check-resume", str(path)])
        self.assertEqual(code, 3)

    def test_private_mode_refuses_the_fictional_persona(self):
        with self.assertRaises(Refused) as caught:
            profile_mod.load(REPO / "persona" / "jane-doe.json")
        self.assertIn("fictional persona", str(caught.exception))

    def test_a_profile_with_contact_fields_is_refused_without_printing_them(self):
        data = dict(PROFILE, email="someone" + "@" + "example.com", phone="(555) 555-0142")
        with self.assertRaises(Refused) as caught:
            profile_mod.load(self.write(data))
        message = str(caught.exception)
        self.assertIn("email, phone", message)
        self.assertNotIn("someone", message)
        self.assertNotIn("0142", message)

    def test_a_profile_not_marked_private_is_refused(self):
        with self.assertRaises(Refused):
            profile_mod.load(self.write({k: v for k, v in PROFILE.items() if k != "private"}))

    def test_countable_months_may_be_fewer_than_the_full_time_years_but_never_more(self):
        data = json.loads(json.dumps(PROFILE))
        data["experience"].update(full_time_years=3, full_time_months=24)  # only some roles count for caps
        self.assertEqual(profile_mod.load(self.write(data))["experience"]["full_time_months"], 24)
        data["experience"]["full_time_months"] = 60
        with self.assertRaises(Exception) as caught:
            profile_mod.load(self.write(data))
        self.assertIn("more than experience.full_time_years allows", str(caught.exception))

    def test_a_missing_private_field_is_named(self):
        data = json.loads(json.dumps(PROFILE))
        del data["experience"]["full_time_months"]
        with self.assertRaises(Exception) as caught:
            profile_mod.load(self.write(data))
        self.assertIn("experience.full_time_months", str(caught.exception))


class PersonalDoorTest(unittest.TestCase):
    def test_private_mode_cannot_reach_the_network_or_start_a_program(self):
        for path in sorted(PERSONAL.glob("*.py")):
            used = {n for n in imports(path) if matches(n, NETWORK | STARTS_PROGRAMS)}
            source = path.read_text(encoding="utf-8")
            with self.subTest(module=path.name):
                self.assertEqual(used, set())
                self.assertNotIn("os.system(", source)
                self.assertNotIn("os.popen(", source)

    def test_private_mode_fetches_only_through_the_loops_board_visit(self):
        calls = set()
        for path in sorted(PERSONAL.glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Attribute) and node.attr in ("get_board", "get", "urlopen"):
                    if isinstance(node.value, ast.Name) and node.value.id in ("fetch", "urllib"):
                        calls.add(f"{path.name}: {node.value.id}.{node.attr}")
        self.assertEqual(calls, {"run.py: fetch.get_board"})  # only as the default `get`, passed to loop._visit


if __name__ == "__main__":
    unittest.main()
