"""S1 collect = JS2's loop.run, imported from JS2's folder, unchanged, with
root = the JS4 project (or a test root). Offline: JS2's own FakeFetch double."""
import json
import tempfile
import unittest
from pathlib import Path

from js4 import collect, deps


class Collect(unittest.TestCase):
    def test_loop_is_js2s_own_file(self):
        loop = deps.js2_loop()
        self.assertTrue(Path(loop.__file__).resolve().is_relative_to(deps.JS2_ROOT))

    def test_collect_writes_only_under_given_root(self):
        fakes = deps.js2_fakes()
        fetch = fakes.FakeFetch({"/boards/gitlab/": fakes.greenhouse_body(1, 2),
                                 "/boards/stripe/": fakes.greenhouse_body(3),
                                 "/postings/palantir": fakes.lever_body("a")})
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for d in ("evidence", "state", "logs"):
                (root / d).mkdir()
            report = collect.collect(root=root, fetch=fetch, approve_new_boards=True)
            self.assertEqual(report["exit"], "finished")
            self.assertEqual(len(fetch.calls), 3)
            log = root / report["log_file"]
            self.assertTrue(log.exists())
            self.assertEqual(json.loads(log.read_text())["boards"]["gitlab"]["postings_in_response"], 2)
            written = {str(f.relative_to(root)).split("/")[0] for f in root.rglob("*") if f.is_file()}
            self.assertLessEqual(written, {"evidence", "state", "logs"})

    def test_boards_are_the_three(self):
        self.assertEqual(collect.BOARDS, ["gitlab", "stripe", "palantir"])
