"""Alex's background: persona/alex_background.json (INTERFACE.md, "Alex's background").

The background has the shape INTERFACE.md's table gives it, every value names its source, and the
values made up on the student's instruction keep the student's rule 2 true: 36 months in all when
co-ops count. persona/alex_morgan.json is carried from JS5 byte for byte and stays so, which is why
the background is a file of its own.
"""

import hashlib
import json
import re
import unittest

from tests.helpers import ROOT

BACKGROUND_PATH = ROOT / "persona" / "alex_background.json"
MONTH = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")
DAY = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])")


def interface_shapes():
    """{key: [the keys of its dict, or [] for a plain value]}, in the order of INTERFACE.md's table."""
    text = (ROOT / "INTERFACE.md").read_text(encoding="utf-8")
    table = text[text.index("**Alex's background**"):text.index("## What each call does")]
    return {key: re.findall(r'"([a-z_]+)":', shape)
            for key, shape in re.findall(r"^\| `([a-z_]+)` \| (.+) \|$", table, re.M)}


class BackgroundTest(unittest.TestCase):

    def setUp(self):
        self.document = json.loads(BACKGROUND_PATH.read_text(encoding="utf-8"))
        self.background = self.document["background"]

    def test_keys_are_the_interface_keys(self):
        shapes = interface_shapes()
        self.assertEqual(len(shapes), 8)
        self.assertEqual(list(self.background), list(shapes))
        for key, keys in shapes.items():
            with self.subTest(key=key):
                if keys:
                    self.assertEqual(sorted(self.background[key]), sorted(keys))
                else:
                    self.assertIsInstance(self.background[key], str)

    def test_values_have_their_types(self):
        b = self.background
        self.assertEqual(b["degree"]["level"], "MS")
        self.assertRegex(b["degree"]["graduation"], MONTH)
        for months in (b["experience"]["full_time_months"], b["experience"]["coop_months"]):
            self.assertIs(type(months), int)
        self.assertTrue(b["experience"]["fields"])
        self.assertEqual(b["location"]["country"], "US")
        self.assertLessEqual(set(b["location"]["settings"]), {"onsite", "hybrid", "remote"})
        for flag in (b["citizenship"]["us_citizen"], b["citizenship"]["permanent_resident"], b["clearance"]["active"],
                     b["work_authorization"]["stem_opt_eligible"], b["sponsorship"]["needed_at_start"],
                     b["sponsorship"]["needed_later"]):
            self.assertIs(type(flag), bool)
        for day in (b["work_authorization"]["opt_start"], b["work_authorization"]["opt_end"], b["earliest_start"]):
            self.assertRegex(day, DAY)

    def test_every_value_names_its_source(self):
        sources, legend = self.document["sources"], self.document["source_legend"]
        self.assertEqual(list(sources), list(self.background))
        for key, source in sources.items():
            with self.subTest(key=key):
                self.assertIn(source, legend)
        self.assertIs(self.document["fictional"], True)

    def test_made_up_experience_keeps_rule_2_at_36_months(self):
        experience = self.background["experience"]
        self.assertEqual(experience["full_time_months"] + experience["coop_months"], 36)
        self.assertLess(experience["full_time_months"], 36)    # three years full time still rules Alex out

    def test_the_carried_persona_is_untouched(self):
        manifest = json.loads((ROOT / "CARRIED.json").read_text(encoding="utf-8"))
        entry = next(e for e in manifest["files"] if e["path"] == "persona/alex_morgan.json")
        data = (ROOT / entry["path"]).read_bytes()
        self.assertEqual(hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest(), entry["blob"])


if __name__ == "__main__":
    unittest.main()
