"""JS5: the claim-to-evidence graph and the link checker (Step 3). Written before jsagent/claimgraph.py."""
import tempfile
import unittest
from pathlib import Path

from jsagent import claimgraph as cg

REPORT = """# Report
The agent looked at 2,480 postings. [C1]
It skipped 95% of the candidate pool. [C2]
Every posting it shortlisted is a great fit for Evan.
This line has no number and is not a claim marker.
It found 3 things in 2 days. [C9]
"""


class TestClaims(unittest.TestCase):
    def test_marked_claims_and_unmarked_factual_sentences(self):
        claims, unmarked = cg.parse_report(REPORT)
        self.assertEqual([c["id"] for c in claims], ["C1", "C2", "C9"])
        self.assertIn("Every posting it shortlisted is a great fit for Evan.", unmarked)   # a claim with no record
        self.assertNotIn("This line has no number and is not a claim marker.", unmarked)

    def test_graph_marks_supported_contradicted_and_unsupported(self):
        registry = {"C1": {"record": "manifest", "check": lambda: (2480, True)},
                    "C2": {"record": "skip_rate", "check": lambda: (0.80, False)}}
        g = cg.graph(REPORT, registry)
        status = {n["id"]: n["status"] for n in g["claims"]}
        self.assertEqual(status, {"C1": "supported", "C2": "contradicted", "C9": "unsupported"})
        self.assertEqual(len(g["unmarked"]), 1)
        self.assertFalse(g["clean"])


class TestBylineIsNotAClaim(unittest.TestCase):
    """The document byline (author, course, date) is metadata, not a claim; a sentence with a number is still a claim."""

    def test_byline_is_skipped_but_a_numbered_sentence_is_not(self):
        text = "# Report\n\nEthan Gomes \u00b7 INFO 7375 \u00b7 2026-12-12\n\nIt skipped 93% of 121 postings.\n"
        _, unmarked = cg.parse_report(text)
        self.assertNotIn("Ethan Gomes \u00b7 INFO 7375 \u00b7 2026-12-12", unmarked)
        self.assertIn("It skipped 93% of 121 postings.", unmarked)


class TestLinks(unittest.TestCase):
    def test_a_link_must_open_and_say_what_it_claims(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "a.md").write_text("The gate refuses a changed proposal.\n")
            md = ('See [the gate](a.md) <!-- says: "refuses a changed proposal" -->.\n'
                  'And [a wrong claim](a.md) <!-- says: "approves anything" -->.\n'
                  'And [a missing file](b.md) <!-- says: "x" -->.\n'
                  'And [no claim given](a.md).\n')
            res = cg.check_links(md, base=t, course_root=t)
            self.assertEqual([r["status"] for r in res], ["ok", "does not say it", "missing", "no claim given"])

    def test_course_repo_links_resolve_to_the_local_clone(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            f = t / "fall-2026" / "ethan-g" / "js2-loop-tools-diff" / "GATE.md"
            f.parent.mkdir(parents=True)
            f.write_text("Allow HTTPS only, on port 443\n")
            url = ("https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/"
                   "fall-2026/ethan-g/js2-loop-tools-diff/GATE.md")
            md = f'[JS2 gate]({url}) <!-- says: "Allow HTTPS only" -->'
            self.assertEqual(cg.check_links(md, base=t, course_root=t)[0]["status"], "ok")


class TestLinkLoophole(unittest.TestCase):
    def test_a_phrase_inside_the_targets_own_hidden_comment_does_not_count(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "b.md").write_text('See [x](c.md) <!-- says: "the decision" -->\n')
            res = cg.check_links('[b](b.md) <!-- says: "the decision" -->', base=t, course_root=t)
            self.assertEqual(res[0]["status"], "does not say it")


if __name__ == "__main__":
    unittest.main()
