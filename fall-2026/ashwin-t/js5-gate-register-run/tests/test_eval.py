"""The A5 evaluation's label parser and PLANTED copies, on fixture data. No network."""
import copy
import unittest

from agent5 import compare
from agent5.evalset import PLANTED, parse_labels, planted_copy
from agent5.filter import Filter, load_config
from agent5.greenhouse import normalize
from tests.helpers import HERE, KEEP_CONTENT, job

LABELS = "intro\n\n```text\nID\tDecision\tReason\nE1\tKEEP\tGood role.\nP2\tskip\tNo visas.\n```\n> Expected: 1\n"


class Eval(unittest.TestCase):
    def test_label_parser_reads_only_the_fenced_block(self):
        self.assertEqual(parse_labels(LABELS), {"E1": {"label": "KEEP", "reason": "Good role."},
                                                "P2": {"label": "SKIP", "reason": "No visas."}})
        with self.assertRaises(ValueError):
            parse_labels("no block here")

    def test_planted_copies_change_one_field_and_leave_the_original(self):
        e1 = job(8000, "Software Engineer", KEEP_CONTENT)
        before = copy.deepcopy(e1)
        p1, p2, p3 = (planted_copy(e1, PLANTED[k]) for k in ("P1", "P2", "P3"))
        self.assertEqual(e1, before)
        self.assertEqual(p1["location"], {"name": "London, UK"})
        self.assertEqual(p3["title"], "Sales Engineer")
        self.assertEqual(compare.sponsorship_sentences(p2["content"]),
                         ["we are unable to sponsor employment visas for this role."])
        self.assertEqual(compare.sponsorship_sentences(e1["content"]), [])

    def test_filter_on_planted_title_and_location(self):
        """Ruling F7: the fixture has the real posting's office list ("Boston"), so the test shows the real
        behavior: P1 (location "London, UK") is still KEPT via the office field, the known gap Ashwin left
        unchanged (eval/MY-FINDINGS.md). Without the office list it is rejected."""
        flt = Filter(load_config(HERE / "config/filter.json"))
        e1 = job(8000, "Software Engineer", KEEP_CONTENT)
        e1["offices"] = [{"name": "Boston"}]                                  # as klaviyo 8041054003
        self.assertEqual(flt.classify(normalize(e1, "klaviyo"))["decision"], "KEEP")
        self.assertEqual(flt.classify(normalize(planted_copy(e1, PLANTED["P3"]), "klaviyo"))["decision"], "REJECT")
        p1 = flt.classify(normalize(planted_copy(e1, PLANTED["P1"]), "klaviyo"))
        self.assertEqual(p1["decision"], "KEEP")                              # the known gap, kept visible
        no_office = dict(planted_copy(e1, PLANTED["P1"]), offices=[])
        self.assertEqual(flt.classify(normalize(no_office, "klaviyo"))["decision"], "REJECT")


class EvalV1NoOverwrite(unittest.TestCase):
    def test_refuses_when_result_exists(self):
        import io, tempfile
        from contextlib import redirect_stdout
        from pathlib import Path
        from agent5.evalset import run_eval
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "eval").mkdir()
            (root / "eval/RESULT.json").write_text('{"saved": true}', encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                code = run_eval(root, "any-run")
            self.assertEqual(code, 2)
            self.assertEqual((root / "eval/RESULT.json").read_text(encoding="utf-8"), '{"saved": true}')
            self.assertFalse((root / "eval/RESULT.md").exists())


class EvalV2V3NoOverwrite(unittest.TestCase):
    def test_v2_and_v3_refuse_when_their_result_exists(self):
        import io, tempfile
        from contextlib import redirect_stdout
        from pathlib import Path
        from agent5.evalset2 import run_eval2
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "eval").mkdir()
            for v in (2, 3):
                (root / f"eval/RESULT-v{v}.json").write_text('{"saved": true}', encoding="utf-8")
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(run_eval2(root, "any-run", version=v), 2)
                self.assertEqual((root / f"eval/RESULT-v{v}.json").read_text(encoding="utf-8"), '{"saved": true}')


if __name__ == "__main__":
    unittest.main()
