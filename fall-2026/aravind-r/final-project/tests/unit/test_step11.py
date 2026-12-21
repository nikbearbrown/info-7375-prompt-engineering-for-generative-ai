"""Held-out labels: a comparison whose v0 is a planted variant is labelled SEEDED-base."""
import unittest

from readback.report import labels


def start(**payload):
    return [{"seq": 1, "type": "run.start", "run_id": "heldout-eval", "payload": payload}]


class HeldoutLabelTests(unittest.TestCase):
    def test_variant_base_is_seeded_base(self):
        e = start(split="heldout", label="LIVE", rubric_v0="out/planted-dev/vague-C2/rubric-variant.md")
        self.assertEqual(labels(e), ["LIVE", "SEEDED-base"])

    def test_dataset_base_has_no_seeded_label(self):
        e = start(split="heldout", label="FIXTURE", rubric_v0=None)
        self.assertEqual(labels(e), ["FIXTURE"])

    def test_dev_runs_are_unchanged(self):
        self.assertEqual(labels(start(split="dev", label="LIVE", rubric_v0=None)), ["LIVE"])


if __name__ == "__main__":
    unittest.main()
