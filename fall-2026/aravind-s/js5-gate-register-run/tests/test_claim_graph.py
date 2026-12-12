"""tools/claim_graph.py fails the way its docstring says: an unsupported claim, a broken record, a removed claim
put back, and a queued posting that changed."""

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("claim_graph", REPO / "tools" / "claim_graph.py")
cg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cg)


class ClaimGraphTests(unittest.TestCase):
    def run_graph(self, report: str, graph: dict, files: dict = None) -> tuple:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "js5").mkdir()
            (root / "js5" / "REPORT.md").write_text(report)
            (root / "js5" / "CLAIM-GRAPH.json").write_text(json.dumps(graph))
            for name, text in (files or {}).items():
                (root / name).write_text(text)
            saved = cg.REPO, cg.REPORT, cg.GRAPH, cg.OUT
            cg.REPO, cg.REPORT = root, root / "js5" / "REPORT.md"
            cg.GRAPH, cg.OUT = root / "js5" / "CLAIM-GRAPH.json", root / "js5" / "CLAIM-GRAPH.md"
            try:
                out = io.StringIO()
                with redirect_stdout(out):
                    code = cg.main([])
                return code, out.getvalue(), cg.OUT.read_text()
            finally:
                cg.REPO, cg.REPORT, cg.GRAPH, cg.OUT = saved

    def test_a_supported_claim_passes_and_a_quote_may_cross_a_wrapped_line(self):
        code, out, page = self.run_graph("- **C1.** It skipped 60%.\n",
                                         {"claims": [{"id": "C1", "evidence": [{"file": "rec.md", "quote": "skipped 12 of 20"}]}]},
                                         {"rec.md": "The agent skipped 12\nof 20 cards."})
        self.assertEqual(code, 0)
        self.assertIn("**supported**", page)

    def test_a_claim_with_no_record_is_unsupported(self):
        code, out, page = self.run_graph("- **C1.** Every shortlisted job is live.\n", {"claims": []})
        self.assertEqual(code, 1)
        self.assertIn("**unsupported**", page)

    def test_a_quote_missing_from_its_record_is_broken(self):
        code, out, page = self.run_graph("- **C1.** It skipped 61%.\n",
                                         {"claims": [{"id": "C1", "evidence": [{"file": "rec.md", "quote": "61%"}]}]},
                                         {"rec.md": "It skipped 60%."})
        self.assertEqual(code, 1)
        self.assertIn("quote not found", out)

    def test_a_removed_claim_put_back_fails(self):
        code, out, _ = self.run_graph("- **C1.** All open.\n\nEvery posting in Jane's queue is still open.\n",
                                      {"claims": [{"id": "C1", "evidence": [{"file": "rec.md", "quote": "open"}]}],
                                       "removed": [{"id": "old", "text": "Every posting in Jane's queue is still open.", "why": "x"}]},
                                      {"rec.md": "open"})
        self.assertEqual(code, 1)
        self.assertIn("removed claim back", out)

    def test_a_queued_posting_that_changed_breaks_the_recomputation(self):
        queue = json.loads((REPO / "js5/queue/queue.v1.json").read_text())
        queue["postings"][0]["title"] = "A title the board never had"
        edge = {"recompute": "queue_still_listed", "run": str(REPO / "runs/2026-12-09T071253.367729Z-W1"),
                "queue": "q.json"}
        code, out, _ = self.run_graph("- **C1.** Still listed.\n", {"claims": [{"id": "C1", "evidence": [edge]}]},
                                      {"q.json": json.dumps(queue)})
        self.assertEqual(code, 1)
        self.assertIn("changed title", out)


if __name__ == "__main__":
    unittest.main()
