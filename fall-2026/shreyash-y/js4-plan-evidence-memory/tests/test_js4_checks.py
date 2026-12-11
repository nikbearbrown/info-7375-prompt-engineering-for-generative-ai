"""The evidence matrix's checks (js4/checks.py), each against a claim that is wrong in the way the check
is meant to catch, and a deliberately wrong check (WV4). Written by Claude Code after the checks and
after smoke run 1 (evidence/smoke-run-1/README.md), so these are regression tests, not tests first."""
import json
import unittest

from js4 import checks


def lever_job(description, lists=(), location="Boston, MA", workplace="onsite", pid="00000000-0000-4000-8000-0000000000aa"):
    return {"id": pid, "text": "Software Engineer", "categories": {"location": location, "allLocations": [location],
            "commitment": "Full-time", "team": "Engineering"}, "workplaceType": workplace,
            "descriptionPlain": description, "lists": [{"text": t, "content": c} for t, c in lists],
            "additionalPlain": "", "createdAt": 1764500000000}


def ctx(job, mode="LIVE", **kw):
    raw = json.dumps([job]).encode()
    base = {"mode": mode, "ats": "lever", "token": "acme", "id": job["id"], "raw": raw, "job": job,
            "notes_read": {"postings": {}, "boards": {}}, "notes_version": 3, "board_prev_observed_at": None,
            "lookup": None, "lookup_body": None, "no_lookup_reason": None}
    base.update(kw)
    return base


def claim(typ, value=None, quotes=(), route="producer", **kw):
    c = {"id": f"lever:acme:x#{typ}", "posting": "lever:acme:x", "type": typ, "value": value, "route": route,
         "quotes": list(quotes)}
    c.update(kw)
    return c


class Pay(unittest.TestCase):
    def test_a_number_that_differs_from_the_sentence_fails(self):
        job = lever_job("The base pay range for this role is $142,000 - $180,000 per year.")
        q = [{"field": "content", "quote": "The base pay range for this role is $142,000 - $180,000 per year."}]
        ok = checks.verify(claim("pay", {"min": 142000, "max": 180000}, q), ctx(job))
        bad = checks.verify(claim("pay", {"min": 99000, "max": 180000}, q), ctx(job))
        self.assertEqual(ok["result"], "verified")
        self.assertEqual(bad["result"], "failed")
        self.assertIn("142000-180000", bad["reason"])

    def test_no_pay_claimed_but_the_posting_states_it_fails(self):
        job = lever_job("Great team. Salary range: $120,000 to $150,000.")
        self.assertEqual(checks.verify(claim("pay", None, searched_terms=["PAY_RE"]), ctx(job))["result"], "failed")


class Sponsorship(unittest.TestCase):
    def test_not_stated_but_a_section_the_producer_skips_says_it_fails(self):
        job = lever_job("We build tools.", lists=[("Legal", "<li>We are unable to sponsor visas for this role.</li>")])
        r = checks.verify(claim("sponsorship", {"stated": False}, searched_terms=["sponsor"]), ctx(job))
        self.assertEqual(r["result"], "failed")
        self.assertIn("unable to sponsor", r["evidence"]["sentences"][0])

    def test_non_discrimination_text_is_not_a_statement_about_work_authorization(self):
        job = lever_job("We do not discriminate on the basis of race, citizenship, national origin or age.")
        self.assertEqual(checks.verify(claim("sponsorship", {"stated": False}, searched_terms=["sponsor"]), ctx(job))["result"],
                         "verified")

    def test_a_quote_that_is_not_in_the_posting_fails(self):
        job = lever_job("We sponsor visas.")
        r = checks.verify(claim("sponsorship", {"stated": True}, [{"field": "content", "quote": "We sponsor H-1B visas."}]), ctx(job))
        self.assertEqual(r["result"], "failed")


class Location(unittest.TestCase):
    def supported(self, quotes):
        return claim("location", {"label": "supported", "conflict": False}, quotes, supporting=quotes, contradicting=[])

    def test_a_remote_claim_with_a_commuting_requirement_elsewhere_fails(self):
        job = lever_job("This is a remote role. You must reside within commuting distance of New York City.",
                        location="Remote - US", workplace="remote")
        r = checks.verify(self.supported([{"field": "location", "quote": "Remote - US"}]), ctx(job))
        self.assertEqual(r["result"], "failed")
        self.assertIn("New York", r["evidence"]["restrictions"][0])

    def test_a_location_quote_about_pay_fails_false_friend_4(self):
        s = "For US-based candidates, the expected cash compensation range is $174,000-$245,000."
        job = lever_job(s, location="North America", workplace="remote")
        r = checks.verify(self.supported([{"field": "location", "quote": "North America"}, {"field": "content", "quote": s}]), ctx(job))
        self.assertEqual(r["result"], "failed")
        self.assertIn("false friend 4", r["reason"])

    def test_a_made_up_quote_fails(self):
        job = lever_job("Hybrid in our Boston office.")
        r = checks.verify(self.supported([{"field": "content", "quote": "Fully remote anywhere."}]), ctx(job))
        self.assertEqual(r["result"], "failed")

    def test_boston_with_no_other_place_is_verified(self):
        job = lever_job("Hybrid in our Boston office three days a week.")
        r = checks.verify(self.supported([{"field": "location", "quote": "Boston, MA"}]), ctx(job))
        self.assertEqual(r["result"], "verified")


class StillListed(unittest.TestCase):
    def test_a_404_from_the_posting_s_own_endpoint_is_gone(self):
        job = lever_job("x")
        lk = {"n": 1, "status": 404, "asked_at": "2026-11-30T23:00:00+00:00", "url": "https://api.lever.co/v0/postings/acme/x"}
        r = checks.verify(claim("still_listed", True), ctx(job, lookup=lk))
        self.assertEqual(r["result"], "failed")
        self.assertIn("404", r["reason"])

    def test_a_200_for_the_same_id_is_verified_and_says_what_it_does_not_show(self):
        job = lever_job("x")
        lk = {"n": 1, "status": 200, "asked_at": "2026-11-30T23:00:00+00:00", "url": "u"}
        r = checks.verify(claim("still_listed", True), ctx(job, lookup=lk, lookup_body=json.dumps({"id": job["id"]}).encode()))
        self.assertEqual(r["result"], "verified")
        self.assertIn("not that the employer is still hiring", r["establishes"])

    def test_seeded_runs_and_ashby_postings_are_not_checked(self):
        job = lever_job("x")
        self.assertEqual(checks.verify(claim("still_listed", True), ctx(job, mode="SEEDED"))["result"], "not-checked")
        self.assertEqual(checks.verify(claim("still_listed", True), ctx(job, ats="ashby"))["result"], "not-checked")

    def test_WV4_the_notes_cannot_confirm_themselves(self):
        """A 'still listed' check that read the notes would confirm the notes' own old fact. The real check
        ignores the notes: with no lookup, a posting the notes call listed stays not-checked."""
        job = lever_job("x")
        notes = {"postings": {"lever:acme:x": {"board": "acme", "id": job["id"], "status": {"value": "listed"}}}, "boards": {}}
        r = checks.verify(claim("still_listed", True), ctx(job, notes_read=notes))
        self.assertEqual(r["result"], "not-checked")

        def wv4(c, cx):  # the wrong version: "confirmed" by the agent's own memory
            listed = any(p["status"]["value"] == "listed" for p in cx["notes_read"]["postings"].values())
            return checks.result(c, "verified" if listed else "failed", "notes say listed", "the notes' own fact")
        self.assertEqual(wv4(claim("still_listed", True), ctx(job, notes_read=notes))["result"], "verified",
                         "WV4 confirms a fact from the memory that holds it: zero confirmations")


class New(unittest.TestCase):
    def test_a_posting_already_in_the_notes_is_not_described_as_new(self):
        """Day 2's report said "new to the notes, not newly posted" for postings that were already in the
        notes (a wording bug; the result was right). Written after Day 2, before the fix."""
        job = lever_job("x")
        notes = {"postings": {"lever:acme:x": {"board": "acme", "id": job["id"], "status": {"value": "listed"}}}, "boards": {}}
        r = checks.verify(claim("new", False), ctx(job, notes_read=notes, board_prev_observed_at="2026-11-25T22:06:57+00:00"))
        self.assertEqual(r["result"], "verified")
        self.assertNotIn("new to the notes", r["establishes"])
        r = checks.verify(claim("new", True), ctx(job, board_prev_observed_at="2026-11-25T22:06:57+00:00"))
        self.assertIn("new to notes v0003", r["establishes"])


class Clocks(unittest.TestCase):
    def test_board_dates_are_compared_as_times_not_as_text(self):
        """20:00 at UTC-5 on the 25th is 01:00 UTC on the 26th: after a check at 22:06 UTC on the 25th.
        As text, "2026-11-25T20" sorts before "2026-11-25T22". Found while writing EVIDENCE.md on
        2026-11-30; written before the fix."""
        job = lever_job("x")
        job["createdAt"] = None
        job.pop("createdAt")
        raw_job = dict(job)
        c = ctx(raw_job, board_prev_observed_at="2026-11-25T22:06:56+00:00")
        c["ats"] = "ashby"
        c["job"] = {"id": job["id"], "publishedAt": "2026-11-25T20:00:00-05:00", "descriptionPlain": "x"}
        c["raw"] = json.dumps({"jobs": [c["job"]]}).encode()
        r = checks.verify(claim("new", True), c)
        self.assertIs(r["evidence"]["posted_after_previous_check"], True)


class OwnRoute(unittest.TestCase):
    def test_a_check_that_is_the_producing_route_cannot_verify(self):
        job = lever_job("The pay is $100,000 - $120,000.")
        q = [{"field": "content", "quote": "The pay is $100,000 - $120,000."}]
        route = "the pay sentence found in the decoded posting and its numbers recomputed"
        r = checks.verify(claim("pay", {"min": 100000, "max": 120000}, q, route=route), ctx(job))
        self.assertEqual(r["result"], "failed")


if __name__ == "__main__":
    unittest.main()
