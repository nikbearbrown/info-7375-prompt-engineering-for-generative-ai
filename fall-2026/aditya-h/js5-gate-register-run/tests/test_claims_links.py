"""Claim-to-evidence graph and link-check tests (written before claims.py / linkcheck.py)."""
import json
import pathlib
import tempfile
import unittest

import claims
import linkcheck


class ClaimGraph(unittest.TestCase):
    def test_supported_unsupported_and_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            rec = pathlib.Path(d) / "rec.json"
            rec.write_text(json.dumps({"evaluated": 40, "skipped": 30}))
            cs = [{"id": "c1", "text": "skipped 75%", "value": 75.0,
                   "evidence": {"file": str(rec), "compute": "100*skipped/evaluated"}},
                  {"id": "c2", "text": "every job is great", "value": None, "evidence": None},
                  {"id": "c3", "text": "skipped 99%", "value": 99.0,
                   "evidence": {"file": str(rec), "compute": "100*skipped/evaluated"}}]
            g = {c["id"]: c for c in claims.graph(cs)}
            self.assertEqual(g["c1"]["status"], "supported")
            self.assertEqual(g["c2"]["status"], "unsupported")
            self.assertEqual(g["c3"]["status"], "contradicted")


class Links(unittest.TestCase):
    def test_link_target_must_contain_claimed_text(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "t.md").write_text("# Target\nThe gate refuses a stale yes.\n")
            (d / "s.md").write_text("See [gate](t.md) <!--says: refuses a stale yes-->\n"
                                    "and [bad](t.md) <!--says: approves everything-->\n"
                                    "and [missing](nope.md) <!--says: x-->\n")
            r = linkcheck.check_file(d / "s.md")
            self.assertEqual([x["ok"] for x in r], [True, False, False])


if __name__ == "__main__":
    unittest.main()
