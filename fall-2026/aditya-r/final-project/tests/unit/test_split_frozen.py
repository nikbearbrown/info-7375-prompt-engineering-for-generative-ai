"""The train/dev split is frozen in data/SPLIT.json and the generated data obeys it.

Guards review round 1's finding: when the split was drawn from the same RNG stream that sampled
rows, editing one concern's templates silently moved other concerns' templates between splits.
Written by Claude (Opus 5.5), 2026-12-18.
"""

import json
import unittest
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"


def rows(name):
    return [json.loads(l) for l in (DATA / name).read_text(encoding="utf-8").splitlines() if l.strip()]


class FrozenSplit(unittest.TestCase):
    def setUp(self):
        self.split = json.loads((DATA / "SPLIT.json").read_text(encoding="utf-8"))
        self.manifest = json.loads((DATA / "MANIFEST.json").read_text(encoding="utf-8"))

    def test_manifest_records_the_frozen_split(self):
        self.assertEqual(self.manifest["families"], self.split["families"])
        self.assertEqual(self.manifest["templates"], self.split["templates"])

    def test_every_row_sits_in_its_frozen_split(self):
        for name, expected in (("train.jsonl", "train"), ("dev.jsonl", "dev")):
            for r in rows(name):
                self.assertEqual(self.split["families"][r["family"]], expected, r["id"])
                self.assertEqual(self.split["templates"][r["template"]], expected, r["id"])

    def test_no_family_or_template_is_shared(self):
        tr, dv = rows("train.jsonl"), rows("dev.jsonl")
        self.assertFalse({r["family"] for r in tr} & {r["family"] for r in dv})
        self.assertFalse({r["template"] for r in tr} & {r["template"] for r in dv})


if __name__ == "__main__":
    unittest.main()
