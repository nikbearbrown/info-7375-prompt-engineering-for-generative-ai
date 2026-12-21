"""scripts/check_links.py (premortem row 19): a link is a claim, and a wrong claim fails."""
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

from sponsorscout import util

spec = importlib.util.spec_from_file_location("check_links", util.ROOT / "scripts" / "check_links.py")
check_links = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_links)


class CheckLinks(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ss-links-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "final-project"
        self.cls = self.tmp / "akshit-v"
        (self.root / "packet").mkdir(parents=True)
        (self.root / "CONTRACT.md").write_text("# Contract\n\n## 3.1 Verdicts\n\nrule 6 is MANUAL-CHECK\n", encoding="utf-8")
        (self.cls / "js5-gate-register-run").mkdir(parents=True)
        (self.cls / "js5-gate-register-run" / "CONTROLLED_FAILURE.md").write_text("## 1. The prediction\n", encoding="utf-8")

    def results(self, body):
        (self.root / "packet" / "05-gates.md").write_text(body, encoding="utf-8")
        rows, bad = check_links.run(self.root, self.cls, self.root / "out")
        return [r[5] for r in rows]

    def test_good_links_pass(self):
        got = self.results('[contract](../CONTRACT.md#31-verdicts) <!-- says: "rule 6 is MANUAL-CHECK" -->\n'
                           '[JS5](../../js5-gate-register-run/CONTROLLED_FAILURE.md) <!-- says: "The prediction" -->\n')
        self.assertEqual(got, ["ok", "ok"])
        self.assertTrue((self.root / "out" / "checks" / "links.md").exists())

    def test_wrong_claims_fail(self):
        got = self.results('[a](../CONTRACT.md) <!-- says: "rule 6 is APPLY" -->\n'
                           '[b](../MISSING.md) <!-- says: "x" -->\n'
                           '[c](../CONTRACT.md)\n'
                           '[d](../CONTRACT.md#no-such-heading) <!-- says: "rule 6" -->\n')
        self.assertEqual(got, ["FAIL: target does not contain the phrase", "FAIL: target does not exist",
                               "FAIL: the link states no claim (no says: comment)", "FAIL: no heading for #no-such-heading"])

    def test_web_links_are_not_checked(self):
        self.assertEqual(self.results("[DOL](https://www.dol.gov/) and [top](#scenario)\n"), [])


if __name__ == "__main__":
    unittest.main()
