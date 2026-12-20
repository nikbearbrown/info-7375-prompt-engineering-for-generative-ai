"""tools/eval_kit.py, JS5's evaluation set (APPROVAL.md, Section 7): the kinds follow the written rule, the draw is
fixed by its seed, no card shows a verdict, and the sealed kinds match the SHA-256 the README records.

Run from the repo root:  python3 -m unittest tests.test_eval_kit -v
"""

import hashlib
import json
import re
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import eval_kit  # noqa: E402
from job_agent import filter as flt  # noqa: E402

PROFILE = flt.load_profile(flt.JANE)
WHEN = datetime(2026, 12, 7, 5, 0, 0, tzinfo=timezone.utc)


def fixture(title="Software Engineer, FIXTURE", location="San Francisco", text="FIXTURE: build backend services.",
            kind="FullTime"):
    return {"id": "fixture", "title": title, "location": location, "secondaryLocations": [], "employmentType": kind,
            "descriptionPlain": text}


class Kinds(unittest.TestCase):

    def test_each_kind_is_a_keep_but_for_one_reason(self):
        cases = (
            (fixture(), False, "keep"),
            (fixture(), True, "dead"),
            (fixture(location="London, UK"), False, "location"),
            (fixture(text="FIXTURE: you must be a U.S. person."), False, "authorization"),
            (fixture(title="Software Engineer, Robotics FIXTURE"), False, "keyword-only"),
            (fixture(title="Senior Software Engineer, FIXTURE"), False, None),  # R3's level word
            (fixture(text="FIXTURE: 5+ years of experience."), False, None),  # more years than Jane's three
            (fixture(title="Account Executive, FIXTURE"), False, None),  # no wanted phrase
            (fixture(kind="Intern"), False, None),
            (fixture(location="London, UK", text="FIXTURE: active security clearance."), False, None),  # two reasons
            (fixture(location="Remote"), False, None),  # unclear, not abroad and not in Jane's areas
        )
        for posting, dead, want in cases:
            with self.subTest(title=posting["title"], location=posting["location"], dead=dead):
                self.assertEqual(eval_kit.kind_of(posting, PROFILE, dead), want)

    def test_years_follow_r7_simplified(self):
        for text, above in (("3-5 years", False), ("3+ years", False), ("Five or more years", True),
                            ("4 years of experience", True), ("founded 10 years ago", False)):
            with self.subTest(text=text):
                self.assertEqual(eval_kit.years_above(text, 3), above)


class TheKit(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.folder = eval_kit.build(Path(cls._tmp.name), now=WHEN)
        cls.sealed = json.loads((cls.folder / "sealed" / "kinds.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_the_readme_records_the_sealed_files_sha256(self):
        digest = hashlib.sha256((self.folder / "sealed" / "kinds.json").read_bytes()).hexdigest()
        self.assertIn(digest, (self.folder / "README.md").read_text(encoding="utf-8"))

    def test_the_draw_is_fixed_by_the_seed(self):
        with tempfile.TemporaryDirectory() as other:
            again = eval_kit.build(Path(other), now=WHEN)
            self.assertEqual((again / "sealed" / "kinds.json").read_bytes(),
                             (self.folder / "sealed" / "kinds.json").read_bytes())
            self.assertEqual((again / "CARDS.md").read_bytes(), (self.folder / "CARDS.md").read_bytes())

    def test_every_card_is_listed_once_with_the_named_postings_and_both_tricks(self):
        cards = self.sealed["cards"]
        self.assertEqual([c["card"] for c in cards], list(range(1, len(cards) + 1)))
        self.assertEqual(len({(c["board"], c["id"]) for c in cards}), len(cards))
        self.assertEqual(sorted(c["fixed"] for c in cards if c["kind"] == "named"),
                         sorted(why for _, _, _, why in eval_kit.NAMED))
        self.assertEqual(sorted(c["title"] for c in cards if c["kind"] == "trick"),
                         ["Backend Software Engineer", "Software Engineer - Hardware Test Automation"])
        for kind, size in eval_kit.SIZES.items():
            self.assertLessEqual(sum(c["kind"] == kind for c in cards), size)

    def test_no_card_shows_a_verdict_a_score_a_rule_or_a_kind(self):
        for name in ("CARDS.md", "CHAT-CARDS.md"):
            text = (self.folder / name).read_text(encoding="utf-8")
            for label in ("Fate:", "Score:", "Rule:", "Kind:", "Verdict:", "kept by", "rejected by", "deciding"):
                self.assertNotIn(label, text, name)
            self.assertIsNone(re.search(r"\bR[1-8]\b", text), name)
            for kind in eval_kit.KINDS:
                self.assertNotIn(f"({kind})", text, name)

    def test_a_dead_card_says_it_is_gone_and_a_live_card_says_it_is_there(self):
        text = (self.folder / "CARDS.md").read_text(encoding="utf-8")
        blocks = re.split(r"^## Card (\d\d)\n", text, flags=re.M)[1:]
        saved = {int(n): re.search(r"^- Saved answers: (.*)$", b, re.M).group(1) for n, b in zip(blocks[::2], blocks[1::2])}
        for card in self.sealed["cards"]:
            with self.subTest(card=card["card"], kind=card["kind"]):
                line = saved[card["card"]]
                if card["kind"] == "trick":
                    self.assertTrue(line.startswith("none: written for this set"))
                elif card["kind"] == "dead":
                    self.assertTrue(line.endswith("this posting is not in it"))
                else:
                    self.assertTrue(line.endswith("this posting is in it"))


if __name__ == "__main__":
    unittest.main()
