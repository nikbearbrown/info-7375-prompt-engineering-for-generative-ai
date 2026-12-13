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
        flt = Filter(load_config(HERE / "config/filter.json"))
        e1 = job(8000, "Software Engineer", KEEP_CONTENT)
        self.assertEqual(flt.classify(normalize(e1, "klaviyo"))["decision"], "KEEP")
        self.assertEqual(flt.classify(normalize(planted_copy(e1, PLANTED["P3"]), "klaviyo"))["decision"], "REJECT")
        self.assertEqual(flt.classify(normalize(planted_copy(e1, PLANTED["P1"]), "klaviyo"))["decision"], "REJECT")


if __name__ == "__main__":
    unittest.main()
