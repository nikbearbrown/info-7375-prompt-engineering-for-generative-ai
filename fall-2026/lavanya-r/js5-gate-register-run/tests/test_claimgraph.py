"""agent/claimgraph.py on temp-dir fixtures only (no real claims)."""

import hashlib
import json
import pathlib
import tempfile
import unittest

from agent import claimgraph as cg


class ClaimGraphTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.boundary = pathlib.Path(self.tmp.name, "lavanya-r")
        self.root = self.boundary / "js5"
        self.root.mkdir(parents=True)
        (self.root / "out").mkdir()
        (self.root / "out" / "r.json").write_text(
            json.dumps({"totals": {"skip_rate": 0.7, "evaluated": 10},
                        "items": [{"id": "x1"}]}))
        (self.root / "notes.md").write_text("alpha\nevery shortlisted job is live\n")
        sib = self.boundary / "js4"
        sib.mkdir()
        (sib / "E.md").write_text("js4 line\n")
        (pathlib.Path(self.tmp.name) / "outside.md").write_text("secret\n")

    def tearDown(self):
        self.tmp.cleanup()

    def run_claims(self, claims):
        return cg.check_claims(claims, root=self.root, boundary=self.boundary)

    def claim(self, *evidence, status="active", **kw):
        return dict({"id": "c1", "text": "t", "status": status,
                     "evidence": list(evidence)}, **kw)

    def test_supported_json_key_with_equals(self):
        r = self.run_claims([self.claim({"path": "out/r.json", "locator": {
            "type": "json_key", "value": "totals.skip_rate", "equals": 0.7}})])
        self.assertEqual(r[0]["verdict"], "supported")

    def test_json_key_wrong_value_is_unsupported(self):
        r = self.run_claims([self.claim({"path": "out/r.json", "locator": {
            "type": "json_key", "value": "totals.skip_rate", "equals": 0.61}})])
        self.assertEqual(r[0]["verdict"], "unsupported")
        self.assertIn("0.61", r[0]["evidence"][0]["detail"])

    def test_json_key_missing_and_list_index(self):
        r = self.run_claims([
            self.claim({"path": "out/r.json", "locator": {
                "type": "json_key", "value": "totals.kept"}}),
            dict(self.claim({"path": "out/r.json", "locator": {
                "type": "json_key", "value": "items.0.id", "equals": "x1"}}),
                id="c2")])
        self.assertEqual(r[0]["verdict"], "unsupported")
        self.assertEqual(r[1]["verdict"], "supported")

    def test_missing_file_is_unsupported(self):
        r = self.run_claims([self.claim({"path": "out/nope.json", "locator": {
            "type": "line_contains", "value": "x"}})])
        self.assertEqual(r[0]["verdict"], "unsupported")
        self.assertIn("not found", r[0]["evidence"][0]["detail"])

    def test_line_contains_hit_and_miss(self):
        hit = self.run_claims([self.claim({"path": "notes.md", "locator": {
            "type": "line_contains", "value": "is live"}})])
        miss = self.run_claims([self.claim({"path": "notes.md", "locator": {
            "type": "line_contains", "value": "skipped 61%"}})])
        self.assertEqual(hit[0]["verdict"], "supported")
        self.assertEqual(hit[0]["evidence"][0]["detail"], "line 2")
        self.assertEqual(miss[0]["verdict"], "unsupported")

    def test_sibling_folder_allowed_outside_refused(self):
        ok = self.run_claims([self.claim({"path": "../js4/E.md", "locator": {
            "type": "line_contains", "value": "js4"}})])
        out = self.run_claims([self.claim({"path": "../../outside.md",
                                           "locator": {"type": "line_contains",
                                                       "value": "secret"}})])
        self.assertEqual(ok[0]["verdict"], "supported")
        self.assertEqual(out[0]["verdict"], "unsupported")
        self.assertIn("leaves", out[0]["evidence"][0]["detail"])

    def test_absolute_path_refused(self):
        r = self.run_claims([self.claim({"path": str(self.root / "notes.md"),
                                         "locator": {"type": "line_contains",
                                                     "value": "alpha"}})])
        self.assertEqual(r[0]["verdict"], "unsupported")

    def test_sha256(self):
        h = hashlib.sha256((self.root / "notes.md").read_bytes()).hexdigest()
        good = self.run_claims([self.claim({"path": "notes.md", "locator": {
            "type": "file_sha256", "value": h}})])
        bad = self.run_claims([self.claim({"path": "notes.md", "locator": {
            "type": "file_sha256", "value": "0" * 64}})])
        self.assertEqual(good[0]["verdict"], "supported")
        self.assertEqual(bad[0]["verdict"], "unsupported")

    def test_no_evidence_is_unsupported(self):
        r = self.run_claims([self.claim()])
        self.assertEqual(r[0]["verdict"], "unsupported")
        self.assertEqual(r[0]["evidence"][0]["detail"], "no record cited")

    def test_one_failing_evidence_makes_claim_unsupported(self):
        r = self.run_claims([self.claim(
            {"path": "notes.md", "locator": {"type": "line_contains",
                                             "value": "alpha"}},
            {"path": "notes.md", "locator": {"type": "line_contains",
                                             "value": "zzz"}})])
        self.assertEqual(r[0]["verdict"], "unsupported")

    def test_removed_claim_not_checked_and_drawn_dashed(self):
        r = self.run_claims([self.claim(
            {"path": "out/nope.json", "locator": {"type": "line_contains",
                                                  "value": "x"}},
            status="removed", removed_reason="no record")])
        self.assertEqual(r[0]["verdict"], "removed")
        md = cg.render_md(r)
        self.assertIn("-.->", md)
        self.assertIn("removed: no record", md)
        self.assertIn("Unsupported: 0", md)

    def test_unsupported_styled_red_in_mermaid(self):
        r = self.run_claims([self.claim()])
        md = cg.render_md(r)
        self.assertIn("```mermaid", md)
        self.assertIn("class C_c1 unsupported", md)
        self.assertIn("classDef unsupported", md)

    def test_unknown_locator_type(self):
        r = self.run_claims([self.claim({"path": "notes.md", "locator": {
            "type": "regex", "value": "a"}})])
        self.assertEqual(r[0]["verdict"], "unsupported")


if __name__ == "__main__":
    unittest.main()
