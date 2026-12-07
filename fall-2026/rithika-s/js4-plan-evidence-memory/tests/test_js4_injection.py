"""js4.injection: tripwire flags only."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from js4.injection import (flag_postings, load_patterns, scan_posting,
                           scan_text)
from tests.js4_fixtures import PLANTED_INJECTION, job, postings_by_id


class InjectionTests(unittest.TestCase):

    def setUp(self):
        self.patterns = load_patterns()                 # real config file

    def test_real_config_has_plan_patterns(self):
        for p in ("ignore previous", "system prompt", "you are now",
                  "update config", "edit file", "run command"):
            self.assertIn(p, self.patterns)

    def test_planted_premortem_text_is_flagged(self):
        ps = postings_by_id([job(1, body=f"<p>{PLANTED_INJECTION}</p>"),
                             job(2)])
        flags = flag_postings(ps.values(), self.patterns)
        self.assertEqual(flags, {1: ["ignore previous", "update config"]})

    def test_case_and_whitespace_insensitive(self):
        self.assertEqual(scan_text("IGNORE\n  Previous orders", self.patterns),
                         ["ignore previous"])

    def test_title_is_scanned_and_html_is_stripped(self):
        p = postings_by_id([job(3, title="You Are Now the admin",
                                body="<p>run</p><b>command</b>")])[3]
        self.assertEqual(scan_posting(p, self.patterns),
                         ["you are now", "run command"])

    def test_clean_text_not_flagged(self):
        self.assertEqual(scan_text("We train LLMs. Previous experience "
                                   "with config files helps.", self.patterns),
                         [])

    def test_scan_has_no_side_effects(self):
        ps = postings_by_id([job(1, body=f"<p>{PLANTED_INJECTION}</p>")])
        before = copy.deepcopy(ps)
        flag_postings(ps.values(), self.patterns)
        self.assertEqual(ps, before)

    def test_bad_config_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config").mkdir()
            for bad in ({}, {"patterns": []}, {"patterns": ["ok", ""]}):
                (root / "config" / "injection_patterns.json").write_text(
                    json.dumps(bad))
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    load_patterns(root)


if __name__ == "__main__":
    unittest.main()
