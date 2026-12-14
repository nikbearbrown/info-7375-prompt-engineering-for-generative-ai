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



class TestCorrectedRules(unittest.TestCase):
    """X1 (Aditya, 2026-12-10): rules S1.1 make every displayed quote reproduce the source text."""

    def test_s1_1_quotes_are_exact_substrings_of_the_source_rendering(self):
        from js5.screen import exact_text
        data = H._data()
        by_key = {p["key"]: p for p in data["postings"]}
        import copy as _c
        d2 = _c.deepcopy(data)
        d2["scope"]["rules_version"] = "S1.1"
        from js5.screen import screen_all
        res = screen_all(d2, keys_expected=())
        n = 0
        for r in res:
            ex = exact_text(by_key[r["key"]]["text"])
            for c in r["claims"]:
                for e in c["evidence"]:
                    if e.get("kind") == "quote":
                        self.assertNotIn("not_verbatim", e)
                        self.assertIn(e["text"], ex)
                        n += 1
        self.assertGreater(n, 1000)

    def test_s1_is_still_the_reviewed_proposal(self):
        p, _ = H.proposal()
        self.assertEqual(fingerprint(p), "da9e85621a96d7ed8f01dc75eb8766dd115697f45192a9b481a2534bafefef8e")


class TestAdityasDecision(unittest.TestCase):
    """His real decision record (transcribed verbatim): DEFER on the original; STALE against the corrected one."""

    def test_defer_on_original_stale_on_corrected(self):
        from js5.gate import gate
        from js5.inputs import allow_list
        d = H.load(H.ROOT / "decisions/D-20261210-01.json")
        for path, want in (("out/runs/production/proposal.json", "DEFERRED"), ("out/runs/corrected/proposal.json", "STALE")):
            p = H.load(H.ROOT / path)
            r = gate(p, d, d["decided_utc"], registry=H.PRODUCTION_REGISTRY, allow_list=allow_list(H.ROOT), production=True)
            self.assertEqual(r["status"], want, path)


if __name__ == "__main__":
    unittest.main()
