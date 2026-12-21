"""checks/validate_packet.py: Chapter 15's structural packet check, extended for JS5 and carried
here from JS5 (commit 41098bdf) on 2026-12-17, changing only this docstring.

The check runs the way a TA would run it (python3 -I, a separate process) on packets built
in a temporary folder, so these tests test the check, not any real packet. Two of them are
Chapter 15's Practice Lab: remove the evidence artifact and see the check fail; supply a long
but meaningless file and see it pass, which is why a person still reviews the packet."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECKER = Path(__file__).resolve().parent.parent / "checks" / "validate_packet.py"
NAMES = ("brief", "data-boundary", "action-surface-map", "plan", "gates", "pre-mortem",
         "evidence", "artifact", "audit-note", "transfer-reflection")
BODY = "# {name}\n\nThis document has enough words to pass a length check.\n"


class ValidatePacketTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.packet = self.base / "packet"
        self.packet.mkdir()
        for name in NAMES:
            self.write(name, BODY.format(name=name))

    def write(self, name, text):
        (self.packet / f"{name}.md").write_text(text, encoding="utf-8")

    def check(self, folder=None):
        done = subprocess.run([sys.executable, "-I", str(CHECKER), str(folder or self.packet)],
                              capture_output=True, text=True)
        return done.returncode, done.stdout, done.stderr

    def test_a_complete_packet_passes_but_still_needs_a_person(self):
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("structurally complete: yes", out)
        self.assertIn("human review: still required", out)

    def test_a_missing_artifact_fails(self):
        (self.packet / "evidence.md").unlink()
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("ISSUE evidence: missing", out)
        self.assertIn("structurally complete: no", out)

    def test_fewer_than_40_characters_fails(self):
        self.write("plan", "# plan\n\nTo do.\n")
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("ISSUE plan: insufficient content", out)

    def test_a_symbolic_link_out_of_the_packet_fails(self):
        outside = self.base / "outside.md"
        outside.write_text(BODY.format(name="outside"), encoding="utf-8")
        (self.packet / "brief.md").unlink()
        (self.packet / "brief.md").symlink_to(outside)
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("ISSUE brief: outside packet", out)

    def test_a_heading_with_nothing_under_it_fails(self):
        self.write("gates", "# gates\n\nThe gate has four outcomes, in this order.\n\n"
                            "## Refused\n\n## Deferred\n\nWhen liveness is stale.\n")
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("ISSUE gates: empty section 'Refused'", out)
        self.assertNotIn("'Deferred'", out)

    def test_a_last_heading_with_nothing_under_it_fails(self):
        self.write("brief", "# brief\n\nWhat this packet is for, in a sentence.\n\n## Open questions\n")
        code, out, _ = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("ISSUE brief: empty section 'Open questions'", out)

    def test_a_heading_followed_by_its_own_subsection_is_not_empty(self):
        self.write("plan", "# plan\n\n## Steps\n\n### Friday\n\nThe live run and the lookups.\n")
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)

    def test_comment_lines_in_a_code_block_are_not_headings(self):
        self.write("evidence", "# evidence\n\nRun the check like this:\n\n```bash\n"
                               "# from the JS5 folder\n# (exit 0 means complete)\n"
                               "python3 -I checks/validate_packet.py packet\n```\n")
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)

    def test_a_long_meaningless_file_passes_because_the_check_reads_only_structure(self):
        self.write("audit-note", "# audit-note\n\n" + "lorem ipsum " * 200)
        code, out, _ = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("human review: still required", out)

    def test_a_folder_that_does_not_exist_is_a_usage_error(self):
        code, _, err = self.check(self.base / "nowhere")
        self.assertEqual(code, 2)
        self.assertIn("usage:", err)

    # Written after checks/validate_packet.py was committed (09502cc7): no test gave the check
    # no folder or two folders, so nothing needed the argument count in main().

    def test_the_packet_folder_must_be_the_one_argument(self):
        for args in ((), (str(self.packet), str(self.packet))):
            with self.subTest(args=args):
                done = subprocess.run([sys.executable, "-I", str(CHECKER), *args],
                                      capture_output=True, text=True)
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
                self.assertIn("usage:", done.stderr)


if __name__ == "__main__":
    unittest.main()
