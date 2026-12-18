"""checks/packet_links.py: a link in the packet is a claim, so the check opens its target.

Each link has an entry in packet/links.json with a phrase the target must contain. The check
runs the way a TA would run it (python3 -I, a separate process). These tests build a small
git clone in a temporary folder (no network), so commit-pinned GitHub links can be opened
with git, the way the real check opens commit-pinned links to earlier work. Carried from JS5
(commit 41098bdf) on 2026-12-17 with only this docstring changed. After the read-only review
that day, Claude Code added two imports and four tests, marked where they start."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

CHECKER = Path(__file__).resolve().parent.parent / "checks" / "packet_links.py"
OWNER_REPO = "student/course"


def git(cwd, *args):
    done = subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                           "-c", "init.defaultBranch=main", *args],
                          cwd=cwd, capture_output=True, text=True, check=True)
    return done.stdout.strip()


class PacketLinksTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.clone = Path(tmp.name) / "clone"
        self.root = self.clone / "assignment"
        self.packet = self.root / "packet"
        self.packet.mkdir(parents=True)
        (self.clone / "old").mkdir()
        (self.clone / "old" / "PLAN.md").write_text("# Plan v0.1\n\nThe filter keeps only U.S. roles.\n",
                                                    encoding="utf-8")
        (self.root / "REGISTER.md").write_text("# Register\n\nThe owner of the agent\nis the student.\n",
                                               encoding="utf-8")
        git(self.clone, "init", "-q")
        git(self.clone, "remote", "add", "origin", f"https://github.com/{OWNER_REPO}.git")
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-q", "-m", "first")
        self.sha = git(self.clone, "rev-parse", "HEAD")

    def pinned(self, path, owner_repo=OWNER_REPO, ref=None):
        return f"https://github.com/{owner_repo}/blob/{ref or self.sha}/{path}"

    def packet_with(self, document, entries=None):
        (self.packet / "evidence.md").write_text(document, encoding="utf-8")
        if entries is not None:
            (self.packet / "links.json").write_text(json.dumps({"links": entries}), encoding="utf-8")

    def check(self):
        done = subprocess.run([sys.executable, "-I", str(CHECKER), str(self.packet)],
                              capture_output=True, text=True)
        return done.returncode, done.stdout, done.stderr

    def test_a_relative_link_whose_target_says_the_phrase_passes(self):
        self.packet_with("See [the register](../REGISTER.md).",
                         [{"in": "evidence.md", "to": "../REGISTER.md",
                           "says": "The owner of the agent is the student."}])
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("OK evidence.md -> ../REGISTER.md", out)

    def test_a_phrase_the_target_does_not_contain_fails(self):
        self.packet_with("See [the register](../REGISTER.md).",
                         [{"in": "evidence.md", "to": "../REGISTER.md", "says": "The owner is the TA."}])
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("ISSUE evidence.md -> ../REGISTER.md: phrase not found", out)

    def test_an_empty_phrase_fails(self):
        self.packet_with("See [the register](../REGISTER.md).",
                         [{"in": "evidence.md", "to": "../REGISTER.md", "says": "  "}])
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("ISSUE evidence.md -> ../REGISTER.md: empty phrase", out)
        self.assertNotIn("OK evidence.md -> ../REGISTER.md", out)

    def test_a_missing_target_fails(self):
        self.packet_with("See [the gate](../GATE.md).",
                         [{"in": "evidence.md", "to": "../GATE.md", "says": "APPROVED"}])
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("ISSUE evidence.md -> ../GATE.md: missing", out)

    def test_a_link_with_no_recorded_phrase_fails(self):
        self.packet_with("See [the register](../REGISTER.md).")
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("ISSUE evidence.md -> ../REGISTER.md: no recorded phrase", out)

    def test_a_recorded_link_that_is_not_in_the_document_fails(self):
        self.packet_with("No links here.",
                         [{"in": "evidence.md", "to": "../REGISTER.md", "says": "is the student"}])
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("ISSUE evidence.md -> ../REGISTER.md: recorded, but not linked in evidence.md", out)

    def test_a_relative_link_out_of_the_assignment_folder_fails(self):
        self.packet_with("See [the old plan](../../old/PLAN.md).",
                         [{"in": "evidence.md", "to": "../../old/PLAN.md", "says": "only U.S. roles"}])
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("ISSUE evidence.md -> ../../old/PLAN.md: outside the assignment folder", out)

    def test_a_pinned_github_link_is_opened_at_its_commit(self):
        (self.clone / "old" / "PLAN.md").write_text("# Plan v0.2\n\nThe filter keeps every role.\n",
                                                    encoding="utf-8")
        git(self.clone, "commit", "-q", "-am", "second")
        link = self.pinned("old/PLAN.md")
        self.packet_with(f"See [the old plan]({link}).",
                         [{"in": "evidence.md", "to": link, "says": "The filter keeps only U.S. roles."}])
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn(f"OK evidence.md -> {link}", out)

    def test_a_pinned_link_whose_commit_lacks_the_phrase_fails(self):
        link = self.pinned("old/PLAN.md")
        self.packet_with(f"See [the old plan]({link}).",
                         [{"in": "evidence.md", "to": link, "says": "The filter keeps every role."}])
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn(f"ISSUE evidence.md -> {link}: phrase not found", out)

    def test_a_pinned_path_that_the_commit_does_not_have_fails(self):
        link = self.pinned("old/GONE.md")
        self.packet_with(f"See [a plan]({link}).", [{"in": "evidence.md", "to": link, "says": "plan"}])
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn(f"ISSUE evidence.md -> {link}: not in this clone at that commit", out)

    # The next three were added on 2026-12-17 after the read-only review (finding 7) and committed
    # before the change. The first and third failed then; the second, which pins what must not change,
    # passed. Why:
    # the README's clone is shallow, so it cannot hold the commits of earlier work, and git must not
    # reach the network to fetch them.
    def test_in_a_shallow_clone_a_commit_it_lacks_is_not_opened(self):
        (self.clone / "old" / "PLAN.md").write_text("# Plan v0.2\n\nThe filter keeps U.S. and Canadian roles.\n",
                                                    encoding="utf-8")
        git(self.clone, "commit", "-q", "-am", "second")
        shallow = self.clone.parent / "shallow"
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{self.clone}", str(shallow)],
                       capture_output=True, text=True, check=True)
        git(shallow, "remote", "set-url", "origin", f"https://github.com/{OWNER_REPO}.git")
        packet = shallow / "assignment" / "packet"
        packet.mkdir(parents=True, exist_ok=True)
        link = self.pinned("old/PLAN.md")
        (packet / "evidence.md").write_text(f"The [first plan]({link}) kept only U.S. roles.", encoding="utf-8")
        (packet / "links.json").write_text(json.dumps({"links": [
            {"in": "evidence.md", "to": link, "says": "keeps only U.S. roles"}]}), encoding="utf-8")
        done = subprocess.run([sys.executable, "-I", str(CHECKER), str(packet)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn(f"NOT OPENED evidence.md -> {link}: its commit is not in this shallow clone", done.stdout)
        self.assertTrue(done.stdout.rstrip().endswith("links: 0 confirmed, 0 issues, 1 not opened"), done.stdout)

    def test_in_a_full_clone_a_commit_it_lacks_is_still_an_issue(self):
        link = self.pinned("old/PLAN.md", ref="0123456789abcdef0123456789abcdef01234567")
        self.packet_with(f"The [plan]({link}).", [{"in": "evidence.md", "to": link, "says": "keeps only U.S. roles"}])
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn(f"ISSUE evidence.md -> {link}: not in this clone at that commit", out)

    def test_git_is_never_allowed_to_reach_the_network(self):
        spec = importlib.util.spec_from_file_location("packet_links_under_test", CHECKER)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        seen = []

        def fake_run(args, **kwargs):
            seen.append(kwargs.get("env") or {})
            return subprocess.CompletedProcess(args, 0, "", "")

        with mock.patch.object(module.subprocess, "run", fake_run):
            module._git(self.clone, "status")
        self.assertEqual(seen[0].get("GIT_ALLOW_PROTOCOL"), "file")
        self.assertEqual(seen[0].get("GIT_NO_LAZY_FETCH"), "1")

    def test_a_github_link_to_a_branch_is_not_pinned(self):
        link = self.pinned("old/PLAN.md", ref="main")
        self.packet_with(f"See [the plan]({link}).", [{"in": "evidence.md", "to": link, "says": "Plan"}])
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn(f"ISSUE evidence.md -> {link}: not pinned to a commit", out)

    def test_a_github_link_to_a_repository_this_clone_does_not_track_fails(self):
        link = self.pinned("old/PLAN.md", owner_repo="someone-else/course")
        self.packet_with(f"See [the plan]({link}).", [{"in": "evidence.md", "to": link, "says": "Plan"}])
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn(f"ISSUE evidence.md -> {link}: not a remote of this clone", out)

    def test_other_web_links_are_listed_as_not_opened(self):
        link = "https://youtu.be/example"
        self.packet_with(f"Watch [the policy video]({link}).",
                         [{"in": "evidence.md", "to": link, "says": "AI Policy"}])
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn(f"NOT OPENED evidence.md -> {link}", out)

    # Added on 2026-12-17 after the read-only review, failing first: the pull request page is on
    # github.com, so the line must not call it a web address outside GitHub.
    def test_a_github_page_that_is_not_a_pinned_file_is_not_called_outside_github(self):
        link = "https://github.com/student/course/pull/83"
        self.packet_with(f"See [the pull request]({link}).",
                         [{"in": "evidence.md", "to": link, "says": "Final project"}])
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn(f"NOT OPENED evidence.md -> {link}: a web address, not a file pinned to a commit; "
                      "this check uses no network, so open it by hand", out)

    def test_a_link_to_a_heading_in_the_same_document_reads_that_document(self):
        self.packet_with("See [the decision](#decision).\n\n## Decision\n\nNarrow the search.\n",
                         [{"in": "evidence.md", "to": "#decision", "says": "Narrow the search."}])
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)

    def test_a_heading_anchor_on_a_file_link_opens_the_file(self):
        self.packet_with("See [the owner](../REGISTER.md#register).",
                         [{"in": "evidence.md", "to": "../REGISTER.md#register", "says": "is the student"}])
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)

    def test_links_json_that_does_not_parse_is_a_usage_error(self):
        self.packet_with("No links here.")
        (self.packet / "links.json").write_text("{", encoding="utf-8")
        code, _, err = self.check()
        self.assertEqual(code, 2)
        self.assertIn("usage:", err)

    # The two tests below were written after checks/packet_links.py was committed (66e94539).
    # A sweep that replaced each statement with `pass` found five statements no test needed;
    # evidence/test-runs/README.md records the sweep and the rerun that shows each one needed.

    def test_the_packet_folder_must_be_the_one_argument(self):
        for args in ((), (str(self.root / "nowhere"),), (str(self.packet), str(self.packet))):
            with self.subTest(args=args):
                done = subprocess.run([sys.executable, "-I", str(CHECKER), *args],
                                      capture_output=True, text=True)
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
                self.assertIn("usage:", done.stderr)

    def test_the_last_line_counts_each_kind_of_link(self):
        web = "https://youtu.be/example"
        self.packet_with(f"See [the register](../REGISTER.md), [its owner](../REGISTER.md#register) "
                         f"and [the policy video]({web}).",
                         [{"in": "evidence.md", "to": "../REGISTER.md", "says": "is the student"},
                          {"in": "evidence.md", "to": "../REGISTER.md#register", "says": "  "},
                          {"in": "evidence.md", "to": web, "says": "AI Policy"}])
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertEqual(out.splitlines()[-1], "links: 1 confirmed, 1 issues, 1 not opened")


if __name__ == "__main__":
    unittest.main()
