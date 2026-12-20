"""Tests of check_reuse.py (REUSE-MAP.md, "How the reuse will be checked").

WRITTEN BY CLAUDE CODE on 2026-12-18, at Yash's request ("Complete check_reuse.py with source hash verification").
Not Yash's tests. Most tests use SYNTHETIC sources and a fake git history. Two use the real reuse/PINS.json:
  - every real COPY equals its pinned source, and every real diff starts from its pinned source (steps 1-3);
  - one changed byte in a real copy is caught (REUSE-MAP.md: "A planted wrong copy ... must make check_reuse.py fail").
Step 4 (each adapted file equals its diff's result) is NOT run on the real files here: wrong_versions.py plants its
wrong versions in adapted files, and this test would then catch every one of them for the wrong reason. The command
`python3 -B check_reuse.py` runs every step on the real files.
"""
import json
import pathlib
import shutil
import tempfile
import unittest

import gate_harness  # noqa: F401  (loads the network guard for this process)
import check_reuse as CR

PROJECT = pathlib.Path(__file__).resolve().parent.parent
SOURCE_COPY = b"def f():\n    return 1\n"
SOURCE_ADAPT = b"line one\nline two\nline three\n"
ADAPTED = b"line one\nline 2, changed\nline three\nline four\n"
SPEC = [("copied.py", "COPY", [("js-a/copied.py", "aaaa1111")]),
        ("adapted.py", "ADAPT", [("js-b/adapted.py", "bbbb2222")])]
REAL_TARGETS = {"postings.py", "job_filter.py", "claims.py", "fingerprint.py", "rules/filter_rules.json",
                "rules/us_locations.json", "rules/boilerplate.json", "persona/priya-nair.resume.example.json",
                "tests/netguard/sitecustomize.py", "policy.py", "pause.py", "proposal.py", "wrong_versions.py",
                "agent.py", "evaluation/evaluate.py"}       # REUSE-MAP.md, "What was actually done"


def temp(test):
    d = tempfile.TemporaryDirectory()
    test.addCleanup(d.cleanup)
    return pathlib.Path(d.name)


class FakeHistory:
    """Stands in for GitHistory: {source path: committed bytes}, or `skip` to act like a clone without the sources."""

    def __init__(self, files, skip=None):
        self.files, self.skip = dict(files), skip

    def full_commit(self, commit):
        if self.skip:
            raise CR.Skip(self.skip)
        return commit.ljust(40, "0")

    def read(self, commit, path):
        if self.skip:
            raise CR.Skip(self.skip)
        if path not in self.files:
            raise CR.PinError(f"git show {commit[:8]}:{path} failed")
        return self.files[path]


def synthetic(test):
    """(project, siblings, history): a pinned SYNTHETIC project with one COPY and one ADAPT."""
    siblings = temp(test)
    project = siblings / "final-project"
    project.mkdir()
    (project / "copied.py").write_bytes(SOURCE_COPY)
    (project / "adapted.py").write_bytes(ADAPTED)
    history = FakeHistory({"js-a/copied.py": SOURCE_COPY, "js-b/adapted.py": SOURCE_ADAPT})
    CR.write_pins(project, *CR.build_pins(project, history, SPEC))
    return project, siblings, history


def statuses(results):
    return {(target, step): status for target, step, status, _ in results}


class Steps(unittest.TestCase):
    def test_a_pinned_project_passes_every_step(self):
        project, siblings, history = synthetic(self)
        got = statuses(CR.check(project, history=history, siblings=siblings))
        self.assertEqual(got, {("copied.py", 1): "PASS", ("copied.py", 5): "PASS", ("adapted.py", 2): "PASS",
                               ("adapted.py", 3): "PASS", ("adapted.py", 4): "PASS", ("adapted.py", 5): "PASS"})
        self.assertEqual(CR.exit_code(CR.check(project, history=history, siblings=siblings), strict=True), 0)

    def test_one_changed_byte_in_a_copy_fails_step_1(self):
        project, siblings, history = synthetic(self)
        data = bytearray((project / "copied.py").read_bytes())
        data[0] ^= 1
        (project / "copied.py").write_bytes(bytes(data))
        results = CR.check(project, history=history, siblings=siblings)
        self.assertEqual(statuses(results)[("copied.py", 1)], "FAIL")
        self.assertEqual(CR.exit_code(results), 1)

    def test_an_adapted_file_changed_after_pinning_fails_step_4(self):
        project, siblings, history = synthetic(self)
        (project / "adapted.py").write_bytes(ADAPTED + b"one more line\n")
        got = statuses(CR.check(project, history=history, siblings=siblings))
        self.assertEqual((got[("adapted.py", 2)], got[("adapted.py", 3)], got[("adapted.py", 4)]),
                         ("PASS", "PASS", "FAIL"))

    def test_a_changed_diff_fails_its_pin(self):
        project, siblings, history = synthetic(self)
        diff = project / "reuse" / "diffs" / "adapted.py.diff"
        diff.write_bytes(diff.read_bytes().replace(b"+line four\n", b"+line FOUR\n"))
        got = statuses(CR.check(project, history=history, siblings=siblings))
        self.assertEqual((got[("adapted.py", 2)], got[("adapted.py", 4)]), ("FAIL", "FAIL"))

    def test_a_pin_that_names_other_source_bytes_fails_steps_3_and_5(self):
        project, siblings, history = synthetic(self)
        pins = CR.load_pins(project)
        pins["entries"][1]["sources"][0]["sha256"] = CR.sha256(b"some other file\n")
        got = statuses(CR.check(project, pins=pins, history=history, siblings=siblings))
        self.assertEqual((got[("adapted.py", 3)], got[("adapted.py", 5)]), ("FAIL", "FAIL"))

    def test_history_that_differs_from_the_pin_fails_step_5(self):
        project, siblings, history = synthetic(self)
        history.files["js-a/copied.py"] = SOURCE_COPY + b"# changed in history\n"
        got = statuses(CR.check(project, history=history, siblings=siblings))
        self.assertEqual((got[("copied.py", 1)], got[("copied.py", 5)]), ("PASS", "FAIL"))

    def test_a_source_folder_changed_after_its_commit_fails_step_5(self):
        project, siblings, history = synthetic(self)
        (siblings / "js-a").mkdir()
        (siblings / "js-a" / "copied.py").write_bytes(SOURCE_COPY + b"# edited in the JS folder\n")
        self.assertEqual(statuses(CR.check(project, history=history, siblings=siblings))[("copied.py", 5)], "FAIL")

    def test_without_the_sources_step_5_is_skipped_never_passed(self):
        project, siblings, _ = synthetic(self)
        results = CR.check(project, history=FakeHistory({}, skip="no git history here"), siblings=siblings)
        got = statuses(results)
        self.assertEqual((got[("copied.py", 5)], got[("adapted.py", 5)]), ("SKIPPED", "SKIPPED"))
        self.assertEqual((got[("copied.py", 1)], got[("adapted.py", 4)]), ("PASS", "PASS"))
        self.assertEqual((CR.exit_code(results), CR.exit_code(results, strict=True)), (0, 1))


class Diffs(unittest.TestCase):
    def test_the_full_context_diff_restores_both_sides_exactly(self):
        source = b"--- not a header\n@@ not a hunk @@\n+plus\n-minus\n form\x0cfeed\ttab\n\n"
        target = b"--- not a header\n@@ changed @@\n+plus\n-minus\n form\x0cfeed\ttab\n\nnew last line\n"
        diff = CR.full_diff(source, target, "a/x", "b/x")
        self.assertTrue(diff.startswith(b"--- a/x\n+++ b/x\n@@ "))
        self.assertEqual(diff.count(b"\n@@ "), 1)                     # one hunk: the whole file
        self.assertEqual(CR.sides(diff), (source, target))

    def test_pin_refuses_a_copy_that_differs_and_an_adaptation_identical_to_its_source(self):
        project, _, history = synthetic(self)
        (project / "copied.py").write_bytes(SOURCE_COPY + b"#\n")
        with self.assertRaises(CR.PinError):
            CR.build_pins(project, history, SPEC[:1])
        (project / "adapted.py").write_bytes(SOURCE_ADAPT)
        with self.assertRaises(CR.PinError):
            CR.build_pins(project, history, SPEC[1:])


class Git(unittest.TestCase):
    def test_a_partial_clone_is_skipped_before_any_git_show(self):
        calls = []

        class Answer:
            def __init__(self, code, out=b""):
                self.returncode, self.stdout, self.stderr = code, out, b""

        def run(cmd, capture_output, env):
            calls.append((cmd, env))
            if "rev-parse" in cmd:
                return Answer(0, b"true\n")
            if "config" in cmd:
                return Answer(0, b"origin\n")                    # extensions.partialclone is set
            return Answer(0, b"downloaded bytes\n")
        history = CR.GitHistory(temp(self), run=run)
        with self.assertRaises(CR.Skip):
            history.read("c5dd2f44", "js3-filter-tool-score/postings.py")
        self.assertFalse([c for c, _ in calls if "show" in c])
        self.assertTrue(all(env.get("GIT_NO_LAZY_FETCH") == "1" for _, env in calls))


    def test_a_partial_clone_marked_only_by_its_remote_is_skipped_too(self):
        """Added 2026-12-19 after the stranger-run preflight: git 2.46 marked a sparse partial clone only with
        remote.origin.promisor = true, and step 5 ran `git show` and failed instead of saying SKIPPED."""
        calls = []

        class Answer:
            def __init__(self, code, out=b""):
                self.returncode, self.stdout, self.stderr = code, out, b""

        def run(cmd, capture_output, env):
            calls.append(cmd)
            if "rev-parse" in cmd:
                return Answer(0, b"true\n")
            if "extensions.partialclone" in cmd:
                return Answer(1)                                   # the older mark is absent
            if "--get-regexp" in cmd:
                return Answer(0, b"remote.origin.promisor true\n")
            return Answer(0, b"downloaded bytes\n")
        with self.assertRaises(CR.Skip):
            CR.GitHistory(temp(self), run=run).read("c5dd2f44", "js3-filter-tool-score/postings.py")
        self.assertFalse([c for c in calls if "show" in c])

class RealPins(unittest.TestCase):
    def test_every_real_copy_equals_its_source_and_every_diff_starts_from_its_source(self):
        pins = CR.load_pins(PROJECT)
        self.assertEqual({e["target"] for e in pins["entries"]}, REAL_TARGETS)
        results = CR.check(PROJECT, steps=(1, 2, 3))
        self.assertEqual([r for r in results if r[2] != "PASS"], [])
        self.assertEqual(len(results), 9 + 2 * 6)                     # step 1 for 9 copies; steps 2-3 for 6 adaptations

    def test_one_changed_byte_in_a_real_copy_is_caught(self):
        folder = temp(self)
        shutil.copytree(PROJECT / "reuse", folder / "reuse")
        pins = CR.load_pins(PROJECT)
        for e in pins["entries"]:
            if e["plan"] == "COPY":
                (folder / e["target"]).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(PROJECT / e["target"], folder / e["target"])
        data = bytearray((folder / "postings.py").read_bytes())
        data[len(data) // 2] ^= 1
        (folder / "postings.py").write_bytes(bytes(data))
        got = statuses(CR.check(folder, steps=(1,)))
        self.assertEqual(got.pop(("postings.py", 1)), "FAIL")
        self.assertEqual(set(got.values()), {"PASS"})
        self.assertEqual(json.loads((folder / "reuse" / "PINS.json").read_text(encoding="utf-8")), pins)


if __name__ == "__main__":
    unittest.main()
