"""JS5, FAILURE.md section 4: the SEEDED timeout option of scripts/js5_gate.py. Written before the option exists.

These tests check only the trigger Ethan specified: the lookup for one chosen posting uses the given timeout, every other posting
uses the normal one, and the substitution is labeled SEEDED in the lookups file. They deliberately do not test what the gate then
decides: that is Ethan's prediction, and it is checked against the real run, not here.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


class TestSeededTimeoutOption(unittest.TestCase):
    def test_only_the_chosen_posting_gets_the_seeded_timeout_and_it_is_labeled(self):
        import js5_gate
        calls = []

        def live(key, timeout=None):
            calls.append((key, timeout))
            return "live"

        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "lookups_release.jsonl"
            lookup = js5_gate.make_lookup(live, log, closed={}, timeouts={"k1": 0.001})
            lookup("k1")
            lookup("k2")
            self.assertEqual(calls, [("k1", 0.001), ("k2", None)])
            lines = [json.loads(l) for l in log.read_text().splitlines()]
            self.assertEqual(len(lines), 1)
            self.assertEqual(lines[0]["key"], "k1")
            self.assertIn("SEEDED", lines[0])
            self.assertIn("0.001", lines[0]["SEEDED"])

    def test_the_lookup_passes_the_timeout_to_the_real_fetcher(self):
        import js5_propose as P
        from jsagent import net
        budgets = json.loads((ROOT / "config" / "budgets.json").read_text())
        js4 = json.loads((ROOT / "config" / "js4_budgets.json").read_text())
        seen = []

        class Fake:
            def get(self, url, timeout):
                seen.append(timeout)
                return net.Response(200, b"{}")

        with tempfile.TemporaryDirectory() as d:
            live = P.Lookups(False, budgets, js4, Path(d) / "l.jsonl")
            live.fetcher = Fake()
            live("lever:zoox:00000000-0000-0000-0000-00000000000a", timeout=0.001)
            live("lever:zoox:00000000-0000-0000-0000-00000000000b")
        self.assertEqual(seen, [0.001, budgets["request_timeout_s"]])


if __name__ == "__main__":
    unittest.main()
