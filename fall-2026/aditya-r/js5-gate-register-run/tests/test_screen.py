"""The screen rules S1 (APPROVAL.md section 12) on real sentences from the 2026-12-06 captures, and on small
constructed postings labeled as such."""
import unittest

from js5.screen import check_authorization, check_level, check_location, fold, sentences
from tests import helpers as H

SUPP = H._data()["supplement"]
GRAD = (2025, 12)


def by_key(res=None):
    return {r["key"]: r for r in (res or H.results())}


def posting(location="", text="", isRemote=None, workplaceType=None, country=None):
    """A CONSTRUCTED posting for a unit test (not a real record)."""
    return {"location": location, "secondary": [], "isRemote": isRemote, "workplaceType": workplaceType, "country": country}


class TestText(unittest.TestCase):
    def test_non_breaking_hyphen_is_folded(self):
        self.assertIn("on-site", fold("periodic on‑site work"))

    def test_us_abbreviation_does_not_split_a_sentence(self):
        s = sentences("Due to federal contract requirements, U.S. citizenship and eligibility for a U.S. government "
                      "secret clearance are required to access classified information. Next sentence.")
        self.assertEqual(len(s), 2)
        self.assertTrue(s[0].endswith("classified information."))


class TestRealRecords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = by_key()

    def test_s50_conflict_not_remote(self):
        s50 = self.r["ashby:notion:85947779-6b87-466a-98bc-30a640448c28"]
        self.assertEqual(s50["disposition"], "DEFER")
        wp = next(c for c in s50["claims"] if c["field"] == "workplace")
        self.assertEqual(wp["value"], "conflicting")
        self.assertIn({"kind": "field", "field": "workplaceType", "value": "Hybrid"}, wp["evidence"])
        self.assertNotIn("LEVEL_EXCLUDED", s50["reasons"])          # "This is NOT a new grad role!" is not about Priya

    def test_federal_role_hyphen_and_citizenship(self):
        r = self.r["greenhouse:databricks:8760167002"]
        self.assertIn("AUTH_EXPLICIT", r["reasons"])
        self.assertIn("LOCATION_CONFLICT", r["reasons"])            # "can be remote" vs "periodic on‑site work"

    def test_figma_equal_opportunity_citizenship_is_not_a_requirement(self):
        for k in ("greenhouse:figma:6233043004", "greenhouse:figma:5551532004"):
            self.assertEqual(self.r[k]["disposition"], "INCLUDE")
            self.assertIn("YEARS_ABOVE_PRIYA", self.r[k]["flags"])

    def test_carried_forward_dead_postings(self):
        for k in ("greenhouse:databricks:6865698002", "greenhouse:databricks:8878946002", "greenhouse:databricks:6865704002"):
            self.assertEqual(self.r[k]["reasons"], ["DEAD"])

    def test_two_graduation_wordings_defer(self):
        self.assertIn("GRAD_WINDOW_CONFLICT", self.r["ashby:notion:e32799d2-8ef8-4803-8189-c72514afa816"]["reasons"])


class TestConstructed(unittest.TestCase):
    def test_isremote_alone_never_remote_in_us(self):
        reason, wp = check_location(posting("San Francisco, California", isRemote=True, workplaceType="Hybrid"), [])
        self.assertEqual(reason, "LOCATION_CONFLICT")
        reason, wp = check_location(posting("San Francisco, California", isRemote=True), [])
        self.assertEqual(reason, "LOCATION_UNCLEAR")

    def test_remote_outside_us(self):
        reason, _ = check_location(posting("Remote - Brazil; Sao Paulo, Brazil"), [])
        self.assertEqual(reason, "LOCATION")

    def test_boston_ok(self):
        reason, wp = check_location(posting("Boston, Massachusetts"), ["This role is based in our Boston office."])
        self.assertIsNone(reason)

    def test_authorization_explicit_versus_silence_versus_negation(self):
        self.assertEqual(check_authorization(["We are unable to sponsor employment visas for this position."], SUPP)[0], "AUTH_EXPLICIT")
        self.assertEqual(check_authorization(["We sponsor H-1B visas. U.S. citizenship is not required."], SUPP)[1], "AUTH_MENTION")
        self.assertEqual(check_authorization(["Build LLM features."], SUPP)[1], "AUTH_NONE_FOUND")
        eeo = "We hire regardless of race, color, citizenship, marital status, or any other characteristic."
        self.assertEqual(check_authorization([eeo], SUPP)[1], "AUTH_NONE_FOUND")
        self.assertIsNone(check_authorization(["gain sponsorship for enterprise wide deployments"], SUPP)[0])

    def test_level(self):
        self.assertIn("LEVEL_EXCLUDED", check_level(["It is not intended for internship, new graduate, or entry-level applicants."], GRAD)[0])
        self.assertEqual(check_level(["This is NOT a new grad role!"], GRAD)[0], [])
        self.assertIn("GRAD_WINDOW", check_level(["You will graduate between fall 2026 and summer 2027 with a degree."], GRAD)[0])
        self.assertEqual(check_level(["You need to graduate by Dec 2026."], GRAD)[0], [])
        self.assertIn("YEARS_ABOVE_PRIYA", check_level(["5+ years of software engineering experience"], GRAD)[1])
        self.assertEqual(check_level(["This role is for early career engineers with 0-2 years of experience."], GRAD)[1], [])


if __name__ == "__main__":
    unittest.main()
