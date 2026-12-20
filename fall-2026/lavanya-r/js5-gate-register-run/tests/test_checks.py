"""PLAN v1 §4b checks C1-C6 on constructed postings (no network)."""

import unittest

from agent import checks

P = {"key": "greenhouse/acme/1", "ats": "greenhouse", "board": "acme",
     "title": "ML Engineer", "locations": ["Boston, MA", "Remote - US"],
     "text": "Pay: $120,000 - $150K per year. We cannot sponsor visas."}


def claim(field, value, quote=""):
    return {"key": P["key"], "field": field, "value": value, "quote": quote}


class TestChecks(unittest.TestCase):
    def test_numbers_normalize(self):
        self.assertEqual(checks.numbers("$180K, 180,000 and 180000"),
                         {180000.0})

    def test_c5_pay_present_and_planted(self):
        good = claim("pay", {"min": 120000, "max": 150000}, "$120,000 - $150K")
        self.assertEqual(checks.c5(good, P)[0], "checked")
        bad = claim("pay", {"min": 120000, "max": 199000}, "$120,000 - $150K")
        self.assertEqual(checks.c5(bad, P)[0], "withdrawn")
        self.assertEqual(checks.c5(claim("pay", "not_stated"), P)[0],
                         "withdrawn")      # the posting has $ amounts

    def test_c4_not_stated_is_wrong_when_words_present(self):
        self.assertEqual(checks.c4(claim("sponsorship", "not_stated"), P)[0],
                         "withdrawn")
        ok = claim("sponsorship", "does_not_offer", "We cannot sponsor visas.")
        self.assertEqual(checks.c4(ok, P)[0], "checked")
        invented = claim("sponsorship", "offers", "We sponsor H-1B.")
        self.assertEqual(checks.c4(invented, P)[0], "withdrawn")

    def test_c3_location_and_remote(self):
        self.assertEqual(checks.c3(claim("location", "Boston, MA"), P,
                                   None)[0], "checked")
        self.assertEqual(checks.c3(claim("location", "Austin, Texas"), P,
                                   None)[0], "withdrawn")
        self.assertEqual(checks.c3(claim("remote", "remote"), P, None)[0],
                         "checked")
        self.assertTrue(checks.c3(claim("remote", "hybrid"), P, None)[0]
                        .startswith("unchecked"))

    def test_c1a_and_c2(self):
        today = {"greenhouse/acme": {"1"}}
        self.assertEqual(checks.c1a("greenhouse/acme/1", today,
                                    {"greenhouse/acme": "ok"})[0], "checked")
        self.assertEqual(checks.c1a("greenhouse/acme/2", today,
                                    {"greenhouse/acme": "ok"})[0], "withdrawn")
        self.assertTrue(checks.c1a("greenhouse/acme/2", today,
                                   {"greenhouse/acme": "timeout"})[0]
                        .startswith("unchecked"))
        posts = {P["key"]: P}
        self.assertEqual(checks.c2(P["key"], {"greenhouse/acme": {"1"}}, {},
                                   posts)[0], "withdrawn")
        sig = {"greenhouse/acme": {("ml engineer",
                                    ("Boston, MA", "Remote - US"))}}
        verdict, why = checks.c2(P["key"], {}, sig, posts)
        self.assertIn("REPOST", why)

    def test_c6_catches_42_vs_99(self):
        md = "- `greenhouse/acme`: 3 live today, 99 new, 1 absent from today's listing\n"
        res = checks.c6(md, {"greenhouse/acme": {"1", "9"}},
                        {"greenhouse/acme": {"1", "2", "3"}})
        bad = [r for r in res if r["verdict"] == "withdrawn"]
        self.assertEqual([r["field"] for r in bad], ["summary.new"])
        self.assertIn("raw recount 2", bad[0]["detail"])


if __name__ == "__main__":
    unittest.main()


class TestAshbyWorkplaceType(unittest.TestCase):
    """JS5: JS4 left 'hybrid' unchecked; Ashby states workplaceType."""
    PA = {"ats": "ashby", "locations": ["Mountain View", "San Francisco"],
          "is_remote": True}
    RAW = {"workplaceType": "Hybrid"}

    def test_not_stated_is_withdrawn_when_ashby_states_hybrid(self):
        verdict, why = checks.c3(claim("remote", "not_stated"), self.PA, self.RAW)
        self.assertEqual(verdict, "withdrawn")
        self.assertIn("Hybrid", why)

    def test_hybrid_checked_and_remote_withdrawn_despite_isRemote_true(self):
        self.assertEqual(checks.c3(claim("remote", "hybrid"), self.PA, self.RAW)[0],
                         "checked")
        self.assertEqual(checks.c3(claim("remote", "remote"), self.PA, self.RAW)[0],
                         "withdrawn")

    def test_no_workplace_type_falls_back_to_old_rule(self):
        self.assertTrue(checks.c3(claim("remote", "hybrid"), self.PA, {})[0]
                        .startswith("unchecked"))


class TestC4Citizenship(unittest.TestCase):
    """Review finding 4: a citizenship/clearance quote supports does_not_offer."""
    TEXT = ("Build data systems for government customers. U.S. citizenship and "
            "eligibility for a U.S. government secret clearance are required.")

    def p(self):
        return {"ats": "greenhouse", "locations": ["Virginia"], "text": self.TEXT,
                "fields": ["content"]}

    def test_citizenship_quote_checks_does_not_offer(self):
        c = claim("sponsorship", "does_not_offer",
                  "U.S. citizenship and eligibility for a U.S. government secret "
                  "clearance are required.")
        self.assertEqual(checks.c4(c, self.p())[0], "checked")

    def test_other_quote_without_sponsor_word_still_withdrawn(self):
        c = claim("sponsorship", "does_not_offer",
                  "Build data systems for government customers.")
        self.assertEqual(checks.c4(c, self.p())[0], "withdrawn")
