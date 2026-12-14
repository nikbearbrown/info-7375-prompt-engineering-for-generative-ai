"""The claim-to-evidence checker on a throwaway folder. Offline."""
import json
import unittest

from agent5.claimcheck import run_check
from tests.helpers import cleanup, make_root


class ClaimCheck(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        (self.root / "claims").mkdir()
        (self.root / "rec.md").write_text("klaviyo: 126 observed\n")

    def tearDown(self):
        cleanup(self.root)

    def write(self, needle, link="rec.md"):
        (self.root / "claims/claims.json").write_text(json.dumps({"claims": [
            {"id": "C1", "claim": "x", "check": {"type": "contains", "path": "rec.md", "all": [needle]}},
            {"id": "C2", "claim": "y", "check": {"type": "unsupported", "why": "no record"}}], "removed": []}))
        (self.root / "NOTE.md").write_text(f"see [the record]({link})\n")

    def test_supported_and_unsupported_pass(self):
        self.write("126 observed")
        self.assertEqual(run_check(self.root), 0)

    def test_a_claim_its_record_does_not_hold_fails(self):
        self.write("127 observed")
        self.assertEqual(run_check(self.root), 1)
        res = json.loads((self.root / "claims/check-result.json").read_text())
        self.assertEqual(res["claims"][0]["result"], "contradicted")

    def test_a_broken_link_fails(self):
        self.write("126 observed", link="missing.md")
        self.assertEqual(run_check(self.root), 1)

    def test_links_are_counted_project_wide_and_for_packet(self):
        self.write("126 observed")
        (self.root / "packet").mkdir()
        (self.root / "packet/a.md").write_text("[up](../rec.md)\n")
        (self.root / "deep/er").mkdir(parents=True)
        (self.root / "deep/er/b.md").write_text("[gone](nothing.md)\n")
        self.assertEqual(run_check(self.root), 1)
        res = json.loads((self.root / "claims/check-result.json").read_text())
        self.assertEqual(len(res["links"]), 3)
        self.assertEqual([l["to"] for l in res["links"] if not l["resolves"]], ["nothing.md"])
        self.assertIn("packet/ alone: 1 links, 0 broken", (self.root / "claims/CHECK.md").read_text())


if __name__ == "__main__":
    unittest.main()
