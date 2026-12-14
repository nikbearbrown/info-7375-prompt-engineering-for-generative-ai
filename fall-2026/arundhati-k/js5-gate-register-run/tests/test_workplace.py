"""Workplace classification tests, written 2026-12-11 BEFORE jsagent5/workplace.py (log 05 shows the failing run).
Why: Arundhati deferred 42d3d934 because both postings looked hybrid while the evidence said 'C-REMOTE fail'.
Her instruction: fix the classification, test it on other postings first, do not loosen anything to make two pass.
Fixtures are SYNTHETIC records shaped like the real Ashby / Greenhouse fields seen in data/raw/2026-12-11."""
import unittest

from jsagent5 import workplace as w


def ashby(wt, remote, loc="San Francisco, California", text="Build things."):
    return ({"id": "notion:x", "board": "notion", "location": loc, "workplace": wt or ("Remote" if remote else None),
             "body": text, "has_body": True},
            {"id": "x", "workplaceType": wt, "isRemote": remote, "location": loc, "descriptionPlain": text})


def gh(loc, html="<p>Build things.</p>", offices=()):
    return ({"id": "stripe:1", "board": "stripe", "location": loc, "workplace": None,
             "body": html.replace("<p>", "").replace("</p>", ""), "has_body": True},
            {"id": 1, "location": {"name": loc}, "offices": [{"name": o} for o in offices],
             "content": html.replace("<", "&lt;").replace(">", "&gt;")})


class Claim(unittest.TestCase):
    def test_ashby_hybrid_with_isremote_true_is_hybrid(self):
        self.assertEqual(w.claim(ashby("Hybrid", True)[0])["value"], "hybrid")

    def test_ashby_remote(self):
        self.assertEqual(w.claim(ashby("Remote", True)[0])["value"], "remote")

    def test_ashby_onsite(self):
        self.assertEqual(w.claim(ashby("OnSite", False)[0])["value"], "onsite")

    def test_no_signal_is_unknown_not_onsite(self):
        self.assertEqual(w.claim(gh("New York, NY")[0])["value"], "unknown")

    def test_greenhouse_remote_in_location(self):
        self.assertEqual(w.claim(gh("US-Remote")[0])["value"], "remote")

    def test_greenhouse_remote_among_cities_is_remote_option(self):
        c = w.claim(gh("US-Remote, Chicago, Seattle")[0])
        self.assertEqual(c["value"], "remote")
        self.assertIn("location", c["basis"])

    def test_greenhouse_hybrid_from_text_carries_quote(self):
        c = w.claim(gh("New York, NY", "<p>This is a hybrid role, in office 3 days a week.</p>")[0])
        self.assertEqual(c["value"], "hybrid")
        self.assertIn("hybrid", c["quote"].lower())

    def test_days_in_office_without_word_hybrid(self):
        self.assertEqual(w.claim(gh("New York, NY", "<p>You will work from our office 3 days a week.</p>")[0])["value"],
                         "hybrid")

    def test_hybrid_as_unrelated_word_is_not_hybrid(self):
        """'hybrid cloud' is a technology, not a work arrangement."""
        self.assertEqual(w.claim(gh("New York, NY", "<p>Experience with hybrid cloud infrastructure.</p>")[0])["value"],
                         "unknown")


class FromSurveyV1(unittest.TestCase):
    """Added after survey v1 (evidence/workplace/survey-2026-12-11-v1.txt), before the fix. Phrases are copied from
    real postings in data/raw/2026-12-11 (ids in each test); the surrounding fixture is SYNTHETIC."""
    def test_hybrid_team_is_culture_not_arrangement(self):  # stripe:8039548
        post, job = gh("South San Francisco, CA", "<ul><li>Collaborate effectively in a distributed and hybrid team, "
                       "maintaining open communication</li></ul>")
        self.assertEqual(w.claim(post)["value"], "unknown")
        self.assertEqual(w.check(w.claim(post), job)["verdict"], "unknown")

    def test_hybrid_background_is_not_arrangement(self):  # figma:6231027004
        post, job = gh("New York, NY", "<ul><li>A design/development hybrid background, or experience building apps</li></ul>")
        self.assertEqual(w.check(w.claim(post), job)["verdict"], "unknown")

    def test_spelled_number_with_digits_days_per_week(self):  # stripe:8123027, stripe:6570253
        for t in ("<ul><li>You will be required to work from the Chicago office three (3) days per week</li></ul>",
                  "<p>This role requires in-office participation three to four (3-4) days per week in our Chicago office.</p>",
                  "<p>held from one of our US hubs (in office 2 days/week) or remotely</p>"):
            post, job = gh("Chicago, IL", t)
            self.assertEqual(w.claim(post)["value"], "hybrid", t)
            self.assertEqual(w.check(w.claim(post), job)["verdict"], "pass", t)

    def test_bullets_without_full_stops_are_separate_sentences(self):  # stripe:8123027 check v1 quoted whole lists
        post, job = gh("Chicago, IL", "<ul><li>Own a hybrid of new and existing accounts</li><li>Work across teams</li>"
                       "<li>Report weekly to the office of the CFO</li></ul>")
        self.assertEqual(w.check(w.claim(post), job)["verdict"], "unknown")


class Check(unittest.TestCase):
    def test_check_reads_workplacetype_before_isremote(self):
        post, job = ashby("Hybrid", True)
        r = w.check(w.claim(post), job)
        self.assertEqual(r["verdict"], "pass")
        self.assertIn("hybrid", r["detail"])

    def test_check_catches_wrong_claim(self):
        post, job = ashby("Hybrid", True)
        r = w.check({"posting": "notion:x", "kind": "workplace", "value": "remote"}, job)
        self.assertEqual(r["verdict"], "fail")

    def test_isremote_alone_when_no_workplacetype(self):
        post, job = ashby(None, True)
        self.assertEqual(w.check({"posting": "notion:x", "kind": "workplace", "value": "remote"}, job)["verdict"], "pass")

    def test_check_unknown_when_no_structured_field_and_no_text(self):
        post, job = gh("New York, NY")
        self.assertEqual(w.check(w.claim(post), job)["verdict"], "unknown")

    def test_check_reads_raw_html_for_greenhouse_hybrid(self):
        post, job = gh("New York, NY", "<p>This is a hybrid role.</p>")
        self.assertEqual(w.check(w.claim(post), job)["verdict"], "pass")

    def test_check_flags_claim_that_missed_hybrid_text(self):
        post, job = gh("New York, NY", "<p>This is a hybrid role.</p>")
        r = w.check({"posting": "stripe:1", "kind": "workplace", "value": "unknown"}, job)
        self.assertEqual(r["verdict"], "fail")


class KnownMiss(unittest.TestCase):
    """Arundhati's review 2026-12-11 (evidence/workplace/REVIEW-arundhati-2026-12-11.md): keep stripe:8352150 as a
    negative case. REAL record from data/raw/2026-12-11. 'hybrid code and no-code automations' is not a workplace."""
    def setUp(self):
        from jsagent4 import collect
        raw = "data/raw/2026-12-11"
        self.post = {p["id"]: p for p in collect.collect(raw, offline=True)[0]}["stripe:8352150"]
        self.job = collect.raw_job(raw, "stripe:8352150")

    def test_check_stays_conservative(self):
        r = w.check({"posting": "stripe:8352150", "kind": "workplace", "value": "unknown"}, self.job)
        self.assertEqual(r["verdict"], "unknown")

    def test_claim_is_a_known_miss_and_the_check_flags_it(self):
        """Pins CURRENT behaviour: the generator says hybrid (wrong), the check disagrees. If the generator is fixed,
        this test must be changed on purpose, not silently."""
        c = w.claim(self.post)
        self.assertEqual(c["value"], "hybrid")
        self.assertEqual(w.check(c, self.job)["verdict"], "fail")


if __name__ == "__main__":
    unittest.main()
