"""Claims and their decision rules (PLAN.md v2 P5, P6, "Claim decision rules"; EVIDENCE-MATRIX rows)."""
import unittest

from tests.js4_helpers import ashby_job, gh_job, mod

FAIRE_PAY = ("Salary Range San Fransisco and New York City : the OTE pay range for this role is "
             "$ 112,000 to $ 154,000 per year.")


def quote(field, q):
    return {"kind": "quote", "field": field, "quote": q}


def verdict(claim, system, job):
    v = mod("claims").verify(claim, system, job)
    assert v.get("rule"), "every verdict names its rule id"
    return v["verdict"]


class Normalise(unittest.TestCase):
    def test_double_escaped_content_is_unescaped_until_stable(self):
        self.assertEqual(mod("claims").normalise("&amp;lt;p&amp;gt;R&amp;amp;D   team&amp;lt;/p&amp;gt;"), "R&D team")

    def test_single_escaped_and_idempotent(self):
        n = mod("claims").normalise
        self.assertEqual(n("&lt;p&gt;Hi&lt;/p&gt;"), "Hi")
        self.assertEqual(n(n("&lt;p&gt;Hi&lt;/p&gt;")), "Hi")

    def test_a_quote_matches_the_normalised_text_not_the_raw_bytes(self):
        job = gh_job(1, content="<p>Our R&D group</p>")
        claim = {"type": "location", "value": "R&D", "evidence": quote("content", "R&D")}
        # Not a location field, so not verified as location; but the quote itself must be found.
        self.assertTrue(mod("claims").quote_found(claim["evidence"], "greenhouse", job))


class Location(unittest.TestCase):
    def test_a_substring_of_the_location_field_is_verified(self):
        job = gh_job(1, location="New York City, NY; San Francisco, CA")
        c = {"type": "location", "value": "San Francisco, CA", "evidence": quote("location.name", "San Francisco, CA")}
        self.assertEqual(verdict(c, "greenhouse", job), "verified")

    def test_a_quote_from_the_wrong_field_is_not_verified(self):
        job = gh_job(1, location="New York City, NY", content="<p>Our San Francisco office is lovely.</p>")
        c = {"type": "location", "value": "San Francisco", "evidence": quote("content", "San Francisco")}
        self.assertNotEqual(verdict(c, "greenhouse", job), "verified")

    def test_a_value_not_in_the_location_field_is_not_verified(self):
        job = gh_job(1, location="New York City, NY")
        c = {"type": "location", "value": "Remote", "evidence": quote("location.name", "Remote")}
        self.assertNotEqual(verdict(c, "greenhouse", job), "verified")

    def test_ashby_hybrid_false_friend_is_not_remote(self):
        # As in the saved poshmark response: "Office" location, isRemote true, workplaceType Hybrid.
        job = ashby_job("p-1", location="US California (Redwood City) - Office", is_remote=True, workplace="Hybrid")
        c = {"type": "remote", "value": "remote", "evidence": quote("isRemote", "true")}
        self.assertEqual(verdict(c, "ashby", job), "contradicted")
        c = {"type": "remote", "value": "hybrid", "evidence": quote("workplaceType", "Hybrid")}
        self.assertEqual(verdict(c, "ashby", job), "verified")

    def test_ashby_remote_is_verified_by_workplace_type(self):
        job = ashby_job("p-2", location="US California - Remote", is_remote=True, workplace="Remote")
        c = {"type": "remote", "value": "remote", "evidence": quote("workplaceType", "Remote")}
        self.assertEqual(verdict(c, "ashby", job), "verified")


class Sponsorship(unittest.TestCase):
    def _c(self, value, q):
        return {"type": "sponsorship", "value": value, "evidence": quote("content", q)}

    def test_employer_sponsored_retirement_plan_is_not_sponsorship(self):
        job = gh_job(1, content="<p>Employer-sponsored retirement plan, dependent on country of employment</p>")
        self.assertNotEqual(verdict(self._c("offered", "Employer-sponsored retirement plan"), "greenhouse", job), "verified")

    def test_sponsored_products_is_not_sponsorship(self):
        job = gh_job(2, content="<p>Sponsored Products is our anchor format.</p>")
        self.assertNotEqual(verdict(self._c("offered", "Sponsored Products"), "greenhouse", job), "verified")

    def test_negation_within_the_window_blocks_offered(self):
        job = gh_job(3, content="<p>We are unable to offer visa sponsorship for this role.</p>")
        self.assertNotEqual(verdict(self._c("offered", "offer visa sponsorship"), "greenhouse", job), "verified")
        self.assertEqual(verdict(self._c("not offered", "unable to offer visa sponsorship"), "greenhouse", job), "verified")

    def test_an_affirmative_phrase_is_offered(self):
        job = gh_job(4, content="<p>Visa sponsorship is available for this role.</p>")
        self.assertEqual(verdict(self._c("offered", "Visa sponsorship is available"), "greenhouse", job), "verified")

    def test_a_negation_more_than_8_words_before_does_not_block(self):
        job = gh_job(5, content="<p>No relocation budget is attached to this role, but after careful review "
                                "visa sponsorship is available.</p>")
        self.assertEqual(verdict(self._c("offered", "visa sponsorship is available"), "greenhouse", job), "verified")

    def test_not_stated_uses_absent_evidence(self):
        absent = {"type": "sponsorship", "value": "not stated",
                  "evidence": {"kind": "absent", "field": "content", "terms": ["visa", "sponsorship", "H-1B"]}}
        self.assertEqual(verdict(absent, "greenhouse", gh_job(6, content="<p>Python and SQL.</p>")), "verified")
        job = gh_job(7, content="<p>Visa sponsorship is available.</p>")
        self.assertNotEqual(verdict(absent, "greenhouse", job), "verified")


class Pay(unittest.TestCase):
    def _c(self, lo, hi, q="$ 112,000 to $ 154,000"):
        return {"type": "pay", "value": {"min": lo, "max": hi, "currency": "USD"}, "evidence": quote("content", q)}

    def test_numbers_re_parsed_from_the_quote(self):
        job = gh_job(1, content=f"<p>{FAIRE_PAY}</p>")
        self.assertEqual(verdict(self._c(112000, 154000), "greenhouse", job), "verified")

    def test_a_wrong_max_or_min_is_contradicted(self):
        job = gh_job(1, content=f"<p>{FAIRE_PAY}</p>")
        self.assertEqual(verdict(self._c(112000, 145000), "greenhouse", job), "contradicted")
        self.assertEqual(verdict(self._c(121000, 154000), "greenhouse", job), "contradicted")

    def test_a_quote_not_in_the_text_is_not_verified(self):
        job = gh_job(1, content=f"<p>{FAIRE_PAY}</p>")
        self.assertNotEqual(verdict(self._c(1, 2, q="$ 1 to $ 2"), "greenhouse", job), "verified")


class Admit(unittest.TestCase):
    def test_a_claim_with_no_evidence_is_dropped_and_logged(self):
        good = {"type": "pay", "value": {"min": 1, "max": 2, "currency": "USD"}, "evidence": quote("content", "$1 to $2")}
        none_ = {"type": "sponsorship", "value": "offered", "evidence": None}
        missing = {"type": "location", "value": "Remote"}
        kept, dropped = mod("claims").admit([good, none_, missing])
        self.assertEqual(kept, [good])
        self.assertEqual(len(dropped), 2)
        for d in dropped:
            self.assertTrue(d["reason"])
            self.assertIn("claim", d)


if __name__ == "__main__":
    unittest.main()
