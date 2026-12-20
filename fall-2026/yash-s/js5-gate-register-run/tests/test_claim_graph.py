"""The claim-graph checker (claim_graph_check.py) and the link checker (link_check.py), on SYNTHETIC files in a
temporary folder. Neither checker imports this project's modules; nothing here makes a request."""
import ast
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import helpers as H
import claim_graph_check as CG
import link_check as LC

IN_GIT = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=H.ROOT, capture_output=True).returncode == 0


class ClaimGraph(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "rec.json").write_text(json.dumps({"skipped": 33, "cases": [{"kind": "dead", "agent": "skip"}] * 3,
                                                        "decisions": {"a": "approve", "b": "refuse"}}))
        (self.root / "log.txt").write_text("17 PASS, 0 FAIL\n")

    def tearDown(self):
        self.tmp.cleanup()

    def run_graph(self, claims, report="See [C01]."):
        (self.root / "graph.json").write_text(json.dumps({"claims": claims}))
        (self.root / "report.md").write_text(report)
        fails, lines, _ = CG.check(self.root, "graph.json", ["report.md"])
        return fails, "\n".join(lines)

    def claim(self, evidence, status="supported", cid="C01", **kw):
        return dict({"id": cid, "claim": "x", "label": "LIVE", "status": status, "evidence": evidence}, **kw)

    def test_a_claim_whose_records_hold_passes(self):
        fails, out = self.run_graph([self.claim([
            {"type": "json", "path": "rec.json", "at": ["skipped"], "equals": 33},
            {"type": "count", "path": "rec.json", "at": ["cases"], "where": {"kind": "dead"}, "equals": 3},
            {"type": "count", "path": "rec.json", "at": ["decisions"], "where": "approve", "equals": 1},
            {"type": "text", "path": "log.txt", "contains": "0 FAIL"}])])
        self.assertEqual(fails, 0, out)

    def test_a_wrong_path_fails(self):
        fails, out = self.run_graph([self.claim([{"type": "json", "path": "missing.json", "at": ["skipped"], "equals": 33}])])
        self.assertEqual(fails, 1)
        self.assertIn("WRONG PATH", out)

    def test_a_value_that_does_not_support_the_claim_fails(self):
        fails, out = self.run_graph([self.claim([{"type": "json", "path": "rec.json", "at": ["skipped"], "equals": 34}])])
        self.assertEqual(fails, 1)
        self.assertIn("DOES NOT SUPPORT", out)

    def test_a_supported_claim_with_no_record_is_an_orphan(self):
        fails, out = self.run_graph([self.claim([])])
        self.assertEqual(fails, 1)
        self.assertIn("ORPHAN", out)

    def test_a_citation_missing_from_the_graph_fails(self):
        fails, out = self.run_graph([self.claim([{"type": "text", "path": "log.txt", "contains": "PASS"}])], "See [C01] and [C02].")
        self.assertEqual(fails, 1)
        self.assertIn("not in the graph", out)

    def test_an_unsupported_claim_must_be_cited_as_unsupported(self):
        c = self.claim([], status="unsupported", why="no record exists")
        self.assertEqual(self.run_graph([c], "See [C01: unsupported].")[0], 0)
        self.assertEqual(self.run_graph([c], "See [C01].")[0], 1)
        self.assertEqual(self.run_graph([dict(c, why="")], "See [C01: unsupported].")[0], 1)     # a reason is required

    @unittest.skipUnless(IN_GIT, "needs this project's git history (read-only)")
    def test_commit_order_is_read_from_git(self):
        ok = CG.check_item(H.ROOT, {"type": "git-order", "before": "66c5656b", "after": "7591cb64"})
        self.assertIn("precedes", ok)
        with self.assertRaises(CG.Bad):
            CG.check_item(H.ROOT, {"type": "git-order", "before": "7591cb64", "after": "66c5656b"})

    def test_the_checkers_import_no_project_module(self):
        project = {p.stem for p in H.ROOT.glob("*.py")}
        for f in ("claim_graph_check.py", "link_check.py"):
            tree = ast.parse((H.ROOT / f).read_text(encoding="utf-8"))
            names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            names |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            self.assertFalse(names & project, f)


class Links(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "target.md").write_text("# Title\n\n## The gate's rules\n\nline\n")

    def tearDown(self):
        self.tmp.cleanup()

    def results(self, text):
        (self.root / "doc.md").write_text(text)
        return [(target, ok) for _, _, target, ok, _ in LC.check_file(self.root / "doc.md")]

    def test_existing_targets_and_anchors_pass(self):
        got = self.results("[a](target.md) [b](target.md#the-gates-rules) [c](target.md#L5) [d](https://example.invalid/x)")
        self.assertTrue(all(ok for _, ok in got), got)

    def test_missing_targets_and_anchors_fail(self):
        got = dict(self.results("[a](nope.md) [b](target.md#no-such-heading) [c](target.md#L99)"))
        self.assertEqual(got, {"nope.md": False, "target.md#no-such-heading": False, "target.md#L99": False})

    def test_links_in_code_are_not_links(self):
        self.assertEqual(self.results("`[a](nope.md)`\n```\n[b](nope.md)\n```\n"), [])


if __name__ == "__main__":
    unittest.main()
