"""The reviewable proposal (APPROVAL.md sections 2-5, 11)."""
import json
import re
import unittest

from js5.canon import fingerprint, leaves
from js5.proposal import render
from tests import helpers as H


class TestProposal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p, cls.blob = H.proposal()
        cls.fp = fingerprint(cls.p)
        cls.view = render(cls.p, cls.fp)

    def test_view_embeds_exact_object(self):
        """Every fingerprinted value is visible: the view ends with the exact object, and its header names its fingerprint."""
        block = self.view.split("## The exact fingerprinted object", 1)[1]
        obj = json.loads(re.search(r"```json\n(.*)\n```", block, re.S).group(1))
        self.assertEqual(obj, self.p)
        self.assertEqual(fingerprint(obj), self.fp)
        self.assertIn(self.fp, self.view.split("\n", 3)[2])
        self.assertGreater(len(list(leaves(self.p))), 100)

    def test_deterministic(self):
        p2, blob2 = H.proposal()
        self.assertEqual(fingerprint(p2), self.fp)
        self.assertEqual(blob2, self.blob)

    def test_covers_section_first_and_not_covered_sections_labeled(self):
        self.assertLess(self.view.index("THIS DECISION COVERS EXACTLY"), self.view.index("NOT COVERED BY THIS DECISION"))
        self.assertEqual(self.view.count("NOT COVERED BY THIS DECISION"), 4)

    def test_s50_needs_a_person_with_question_to_priya(self):
        s50 = next(i for i in self.p["needs_a_person"] if i["key"].endswith("85947779-6b87-466a-98bc-30a640448c28"))
        self.assertTrue(s50["questions"][0]["to"].startswith("Priya Nair (the candidate)"))
        self.assertIn("San Francisco, California", s50["questions"][0]["question"])

    def test_observation_is_never_a_liveness_claim(self):
        self.assertIn("cannot establish that a job is live today", self.p["scope"]["observation_note"])
        for it in self.p["covered"] + self.p["needs_a_person"]:
            obs = next(c for c in it["claims"] if c["field"] == "observation")["value"]
            self.assertTrue(obs.startswith("observed present in "), obs)
            self.assertTrue(obs.endswith("(not a claim that it is open now)"), obs)


if __name__ == "__main__":
    unittest.main()
