"""The tool evidence matrix checks (PLAN.md section 6), S3 labels, and the recount. Postings are CONSTRUCTED."""
import unittest

from agent4 import evidence as ev, liveness
from agent4.fetch import Response
from tests import wrong_versions as wv


class Remote(unittest.TestCase):
    def test_ashby_fields_agree_and_disagree(self):
        self.assertEqual(ev.check_remote({"value": "remote"}, {"workplaceType": "Remote", "isRemote": True}, "ashby")["status"], "verified")
        self.assertEqual(ev.check_remote({"value": "remote"}, {"workplaceType": "Hybrid", "isRemote": False}, "ashby")["status"], "failed")
        r = ev.check_remote({"value": "remote"}, {"workplaceType": "Hybrid", "isRemote": True}, "ashby")   # C4
        self.assertEqual(r["status"], "cannot_check")
        self.assertIn("disagree", r["why"])

    def test_greenhouse_cannot_check(self):
        self.assertEqual(ev.check_remote({"value": "hybrid"}, {}, "greenhouse")["status"], "cannot_check")


TEXT = ("You will build pipelines. We are unable to sponsor visas for this role. "
        "The base salary range for this role is $150,000 - $190,000 per year. "
        "We offer a 401(k) match up to $6,000.")


class Sponsorship(unittest.TestCase):
    def test_rule(self):
        q = "We are unable to sponsor visas for this role."
        self.assertEqual(ev.check_sponsorship({"value": "does_not_sponsor", "quote": q}, TEXT)["status"], "verified")
        r = ev.check_sponsorship({"value": "sponsors", "quote": q}, TEXT)          # the quote says the opposite
        self.assertEqual((r["status"], r["check_value"]), ("failed", "does_not_sponsor"))

    def test_invented_quote_and_no_quote(self):
        self.assertEqual(ev.check_sponsorship({"value": "sponsors", "quote": "We sponsor H-1B visas"}, TEXT)["status"], "failed")
        self.assertEqual(ev.check_sponsorship({"value": "sponsors", "quote": ""}, TEXT)["status"], "failed")

    def test_reopened_R1_does_not_say_reads_the_text(self):
        self.assertEqual(ev.check_sponsorship({"value": "does_not_say", "quote": ""}, TEXT)["status"], "failed")   # TEXT says "unable to sponsor"
        self.assertEqual(ev.check_sponsorship({"value": "does_not_say", "quote": ""}, "We build pipelines.")["status"], "verified")

    def test_quote_about_something_else_fails(self):
        r = ev.check_sponsorship({"value": "sponsors", "quote": "You will build pipelines."}, TEXT)
        self.assertEqual(r["status"], "failed")


class Pay(unittest.TestCase):
    def test_pay_phrase_sentence(self):
        self.assertEqual(ev.check_pay({"min": 150000, "max": 190000}, TEXT, {}, "greenhouse")["status"], "verified")

    def test_changed_number_fails(self):
        self.assertEqual(ev.check_pay({"min": 150000, "max": 199000}, TEXT, {}, "greenhouse")["status"], "failed")

    def test_non_pay_dollars_cannot_be_verified(self):        # C6: a regex/verbatim match alone never passes
        r = ev.check_pay({"min": 6000, "max": None}, TEXT, {}, "greenhouse")
        self.assertEqual(r["status"], "cannot_check")

    def test_reopened_R2_no_pay_reads_the_text(self):
        self.assertEqual(ev.check_pay({"min": None, "max": None}, TEXT, {}, "greenhouse")["status"], "failed")     # TEXT states a range
        self.assertEqual(ev.check_pay({"min": None, "max": None}, "A 401(k) match up to $6,000.", {}, "greenhouse")["status"], "verified")

    def test_lever_salary_range(self):
        raw = {"salaryRange": {"min": 100, "max": 200, "currency": "USD"}}
        self.assertEqual(ev.check_pay({"min": 100, "max": 200}, "", raw, "lever")["status"], "verified")
        self.assertEqual(ev.check_pay({"min": 100, "max": 250}, "", raw, "lever")["status"], "failed")


class Liveness(unittest.TestCase):
    class T:
        def __init__(self, status):
            self.status, self.urls = status, []

        def get(self, url, timeout):
            self.urls.append(url)
            s = self.status.get(url.split("/")[-1].split("?")[0])
            return Response("ok" if s == 200 else "transient" if s is None else "http_error", s, b"{}" if s else None,
                            "" if s in (200, 404) else "HTTP 429" if s else "timeout")

    def test_labels_cap_and_order(self):
        t = self.T({"1": 200, "2": 404, "3": 429, "4": None})
        new = ["greenhouse:f:1"]
        gone = ["greenhouse:f:2", "lever:s:3", "greenhouse:f:4", "greenhouse:f:5", "ashby:a:6"]
        r = liveness.check(new, gone, {}, t, cap=4, deadline=float("inf"))
        # disappeared go oldest-remembered first, ties by id: with no memory dates that is id order,
        # so greenhouse:f:2, :4, :5 are checked and lever:s:3 is the one the cap leaves unchecked.
        self.assertEqual({k: v["label"] for k, v in r.items()},
                         {"greenhouse:f:1": "live", "greenhouse:f:2": "gone", "greenhouse:f:4": "error",
                          "greenhouse:f:5": "error", "lever:s:3": "unchecked", "ashby:a:6": "absent_from_list"})
        self.assertEqual(r["greenhouse:f:5"]["reason"], "timeout")
        self.assertTrue(t.urls[0].endswith("/1"))           # kept new postings first (C2)
        liveness.edge_test(new + gone, r, cap_or_clock_hit=True)


class Recount(unittest.TestCase):
    TRUTH = {"greenhouse:figma.new": 42, "liveness.gone": 3}

    def test_planted_error_is_caught(self):
        planted = {"counts": {"greenhouse:figma.new": 99, "liveness.gone": 3}, "text": "Figma had 99 new postings."}
        bad = ev.recount(planted, self.TRUTH)
        self.assertEqual({(b["field"], b["summary"]) for b in bad}, {("greenhouse:figma.new", 99), ("text", 99)})
        self.assertEqual(wv.trust_the_summary(planted, self.TRUTH), [])   # the wrong version publishes it

    def test_true_summary_passes(self):
        ok = {"counts": dict(self.TRUTH), "text": "Figma had 42 new postings on 2026-12-06; 3 are gone."}
        self.assertEqual(ev.recount(ok, self.TRUTH), [])


if __name__ == "__main__":
    unittest.main()
