"""tools/score_eval.py: it refuses a changed seal or incomplete labels, counts a "?" apart, and scores the real kit.

Run from the repo root:  python3 -m unittest tests.test_score_eval
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import score_eval  # noqa: E402

KIT = REPO / "js5" / "eval" / "2026-12-07T044944Z"


class Refusals(unittest.TestCase):
    def copy_kit(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        kit = Path(tmp.name) / KIT.name
        shutil.copytree(KIT, kit)
        return kit

    def test_a_changed_seal_is_refused(self):
        kit = self.copy_kit()
        sealed = kit / "sealed" / "kinds.json"
        sealed.write_bytes(sealed.read_bytes().replace(b'"keep"', b'"skip"', 1))
        with self.assertRaisesRegex(score_eval.Refused, "SHA-256"):
            score_eval.read_inputs(kit, check_git=False)

    def test_a_missing_label_is_refused(self):
        kit = self.copy_kit()
        data = json.loads((kit / "labels.json").read_text(encoding="utf-8"))
        data["labels"] = data["labels"][:-1]
        (kit / "labels.json").write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(score_eval.Refused, "not exactly the kit's"):
            score_eval.read_inputs(kit, check_git=False)

    def test_a_label_outside_the_three_is_refused(self):
        kit = self.copy_kit()
        data = json.loads((kit / "labels.json").read_text(encoding="utf-8"))
        data["labels"][0]["label"] = "maybe"
        (kit / "labels.json").write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(score_eval.Refused, "keep, skip or"):
            score_eval.read_inputs(kit, check_git=False)


class Counts(unittest.TestCase):
    def test_a_question_mark_is_never_agreement_or_disagreement(self):
        rows = [{"agent": "keep", "label": "keep"}, {"agent": "skip", "label": "keep"},
                {"agent": "keep", "label": "skip"}, {"agent": "skip", "label": "?"}]
        c = score_eval.counts(rows)
        self.assertEqual((c["agree"], c["question"], c["kept_but_label_skip"], c["skipped_but_label_keep"]),
                         (1, 1, 1, 1))
        self.assertEqual(c["agent_skips"], 2)


class RealKit(unittest.TestCase):
    def test_every_card_is_scored_and_the_report_is_the_same_twice(self):
        rows, c, live, version = score_eval.score(KIT, check_git=False)
        self.assertEqual(len(rows), 20)
        self.assertTrue(all(r["agent"] in ("keep", "skip") for r in rows))
        self.assertTrue(all(r["agent"] == "skip" for r in rows if r["kind"] == "dead"))
        first = score_eval.report(KIT, rows, c, live, version)
        again = score_eval.report(KIT, *score_eval.score(KIT, check_git=False))
        self.assertEqual(first, again)


if __name__ == "__main__":
    unittest.main()
