"""JS5: records written by the agent do not contain local absolute paths (they would carry the machine's account name).
Written before the change to jsagent/claimgraph.py and jsagent/js5run.py."""
import json
import tempfile
import unittest
from pathlib import Path

from jsagent import claimgraph as cg
from jsagent import js5run


class TestNoLocalPaths(unittest.TestCase):
    def test_link_results_record_relative_paths(self):
        with tempfile.TemporaryDirectory() as d:
            base, course = Path(d) / "repo" / "packet", Path(d) / "course"
            base.mkdir(parents=True)
            (base.parent / "A.md").write_text("The gate has four answers.\n")
            (course / "fall-2026").mkdir(parents=True)
            (course / "fall-2026" / "B.md").write_text("Hello from JS1.\n")
            md = ('[a](../A.md) <!-- says: "The gate has four answers." -->\n'
                  '[b](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/B.md)'
                  ' <!-- says: "Hello from JS1." -->\n')
            res = cg.check_links(md, base=base, course_root=course)
            self.assertEqual([r["status"] for r in res], ["ok", "ok"])
            self.assertNotIn(d, json.dumps(res))
            self.assertEqual(res[1]["resolved"], "<course repo>/fall-2026/B.md")

    def test_evaluation_records_the_snapshot_by_name(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(js5run.snapshot_label(Path(d) / "snapshot" / "2026-12-12"), "snapshot/2026-12-12")


if __name__ == "__main__":
    unittest.main()
