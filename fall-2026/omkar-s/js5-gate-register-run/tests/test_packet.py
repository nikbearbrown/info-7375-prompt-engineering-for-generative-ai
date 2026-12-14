"""Chapter 15's packet cases on my own validator, plus the link checker. Offline; temp folders only."""
import os
import shutil
import tempfile
import unittest

from js5 import packet as K


class PacketTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="js5-packet-")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def w(self, name, text):
        with open(os.path.join(self.d, name), "w") as f:
            f.write(text)

    def test_empty_folder_reports_ten_missing(self):
        r = K.validate_packet(self.d)
        self.assertEqual(len(r["issues"]), 10)
        self.assertTrue(all(i.endswith("missing") for i in r["issues"]))
        self.assertIn("understanding", r["human_review"])

    def test_short_brief_is_insufficient_not_missing(self):
        self.w("brief.md", "short")
        r = K.validate_packet(self.d)
        self.assertIn("brief: insufficient content", r["issues"])
        self.assertEqual(len(r["issues"]), 10)

    def test_symlink_outside_the_packet_is_caught_before_presence(self):
        os.symlink("/etc/hosts", os.path.join(self.d, "brief.md"))
        self.assertIn("brief: outside packet", K.validate_packet(self.d)["issues"])

    def test_ten_meaningless_files_pass_structure(self):
        for n in K.ARTIFACTS:
            self.w(n + ".md", "x" * 50)
        self.assertTrue(K.validate_packet(self.d)["structurally_complete"])  # the decisive counterexample

    def test_link_without_a_says_title_is_a_problem(self):
        self.w("t.md", "# Target\nThe gate refuses.\n")
        self.w("a.md", "[t](t.md)\n")
        self.assertIn("has no", K.check_links(self.d, base=self.d)["problems"][0])

    def test_link_that_says_what_the_target_says_passes(self):
        self.w("t.md", "# 5. Stop conditions\nA failed check is **not** an identical retry.\n")
        self.w("a.md", '[t](t.md#5-stop-conditions "says: A failed check is not an identical retry")\n')
        r = K.check_links(self.d, base=self.d)
        self.assertEqual((r["ok"], r["problems"]), (1, []))

    def test_wrong_phrase_wrong_anchor_and_missing_target_are_each_caught(self):
        self.w("t.md", "# Real heading\nsomething else\n")
        self.w("a.md", '[1](t.md "says: the gate refuses")\n[2](t.md#nope "says: something")\n'
                       '[3](gone.md "says: x")\n')
        p = " ".join(K.check_links(self.d, base=self.d)["problems"])
        self.assertIn("does not say", p)
        self.assertIn("no heading with anchor", p)
        self.assertIn("does not exist", p)

    def test_github_heading_slugs(self):
        self.assertEqual(K.slug("5. Stop conditions and refusal paths"), "5-stop-conditions-and-refusal-paths")
        self.assertEqual(K.slug("## Sign-off — Job-Search Agent 1".lstrip("# ")), "sign-off--job-search-agent-1")


if __name__ == "__main__":
    unittest.main()
