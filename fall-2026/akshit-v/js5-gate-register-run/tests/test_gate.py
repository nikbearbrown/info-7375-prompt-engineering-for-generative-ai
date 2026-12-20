"""The gate (APPROVAL.md 2-6) and the eligibility rules. Every posting here is CONSTRUCTED."""
import copy
import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from unittest import mock

from agent5 import eligibility as el, evidence as ev, gate, proposal as prop
from agent5.fetch import Response

NOW = datetime(2026, 12, 13, 15, 0, tzinfo=timezone.utc)


def d(i, score=8, decision="eligible", claims=None):
    return {"id": f"greenhouse:figma:{i}", "board": "greenhouse:figma", "title": f"Data Engineer {i}",
            "location": "New York, NY", "url": f"https://boards-api.greenhouse.io/v1/boards/figma/jobs/{i}",
            "score": score, "claims": claims or {"live": {"value": "live", "status": "verified"}},
            "decision": decision, "rule": "APPROVAL 2", "why": ""}


class Live:
    def __init__(self, status):
        self.status = status

    def get(self, url, timeout):
        s = self.status
        return Response("ok" if s == 200 else "http_error", s, b"{}", "")


def proposal(n=3):
    return prop.build([d(i) for i in range(n)], "r1", {"boards": list(el.SCOPE), "run_date": "2026-12-13"}, created=NOW)


def approve(p, by="Akshit Verma", fp=None):
    return {"decision": "approve", "by": by, "at": NOW.isoformat(), "fingerprint": fp or prop.fingerprint(p),
            "expires": p["expires"], "reason": ""}


class Fingerprint(unittest.TestCase):
    def test_one_changed_posting_changes_it_and_the_old_yes_stops_counting(self):
        p = proposal()
        yes = approve(p)
        self.assertTrue(gate.predicate(p, yes, now=NOW, transport=Live(200))["counts"])
        q = copy.deepcopy(p)
        q["shortlist"][1]["claims"]["pay"] = {"value": None, "min": 150000, "max": 199000, "status": "verified"}
        self.assertNotEqual(prop.fingerprint(p), prop.fingerprint(q))
        r = gate.predicate(q, yes, now=NOW, transport=Live(200))
        self.assertEqual(r["answer"], "no")
        self.assertIn("fingerprint mismatch", r["reasons"][0])

    def test_stored_fingerprint_is_not_trusted(self):
        p = proposal()
        yes = approve(p)
        q = copy.deepcopy(p)
        q["shortlist"][0]["title"] = "Something else"      # content changed, stored field left as it was
        self.assertEqual(q["fingerprint"], p["fingerprint"])
        self.assertEqual(gate.predicate(q, yes, now=NOW, transport=Live(200))["answer"], "no")

    def test_same_content_same_fingerprint(self):
        self.assertEqual(prop.fingerprint(proposal()), prop.fingerprint(proposal()))


class Predicate(unittest.TestCase):
    def test_expired(self):
        p = proposal()
        r = gate.predicate(p, approve(p), now=NOW + timedelta(days=10), transport=Live(200))
        self.assertEqual(r["answer"], "no")
        self.assertIn("expired", " ".join(r["reasons"]))

    def test_only_I_may_approve(self):
        p = proposal()
        self.assertEqual(gate.predicate(p, approve(p, by="Claude"), now=NOW, transport=Live(200))["answer"], "no")

    def test_dead_at_check_time_is_no_and_unreachable_is_not_yet(self):
        p = proposal()
        self.assertEqual(gate.predicate(p, approve(p), now=NOW, transport=Live(404))["answer"], "no")
        self.assertEqual(gate.predicate(p, approve(p), now=NOW, transport=Live(503))["answer"], "not yet")

    def test_failed_claim_is_no(self):
        p = prop.build([d(1, claims={"pay": {"value": None, "status": "failed"}})], "r", {}, created=NOW)
        self.assertEqual(gate.predicate(p, approve(p), now=NOW, transport=Live(200))["answer"], "no")

    def test_refuse_and_defer_decisions(self):
        p = proposal()
        self.assertEqual(gate.predicate(p, {**approve(p), "decision": "refuse"}, now=NOW, transport=Live(200))["answer"], "no")
        self.assertEqual(gate.predicate(p, {**approve(p), "decision": "defer"}, now=NOW, transport=Live(200))["answer"], "not yet")
        self.assertEqual(gate.predicate(p, None, now=NOW)["answer"], "not yet")

    def test_a_process_without_a_terminal_cannot_decide(self):
        with mock.patch("sys.stdin", io.StringIO("whatever\n")), redirect_stdout(io.StringIO()) as out:
            self.assertFalse(gate.confirm_interactively("abcdef0123"))
        self.assertIn("interactive terminal", out.getvalue())


class AttentionBudget(unittest.TestCase):
    def test_CONSTRUCTED_queue_of_30_gives_25_and_5_waiting(self):
        p = prop.build([d(i, score=30 - i) for i in range(30)], "r", {}, created=NOW)
        self.assertEqual((len(p["shortlist"]), len(p["second_review"])), (25, 5))
        self.assertEqual(p["shortlist"][0]["score"], 30)                     # top 25 by score
        self.assertEqual(set(p["second_review"]), {f"greenhouse:figma:{i}" for i in range(25, 30)})


class Rules(unittest.TestCase):
    def test_location(self):
        P = lambda loc, board="greenhouse:figma": {"location": loc, "board": board}
        self.assertEqual(el.us_location(P("San Francisco, CA • New York, NY • United States"), {})[0], "us")
        self.assertEqual(el.us_location(P("London, England"), {})[0], "non_us")
        self.assertEqual(el.us_location(P("Remote"), {})[0], "unknown")
        self.assertEqual(el.us_location(P("Stockholm", "lever:spotify"), {"country": "SE"})[0], "non_us")

    def test_citizenship_false_friends_and_a_real_requirement(self):
        eeo = "We do not discriminate regardless of race, color, age, citizenship, marital status, or disability."
        iceberg = "We make Apache Iceberg a first-class citizen in our data ecosystem."
        real = "Applicants must be a U.S. citizen and able to obtain a security clearance."
        self.assertIsNotNone(el.CITIZEN_WORD.search(eeo))               # the naive rule is fooled
        self.assertIsNone(el.citizenship_requirement(eeo + " " + iceberg))
        self.assertIsNotNone(el.citizenship_requirement(real))

    def test_sponsorship_false_friend_old_rule_vs_v2(self):
        s = "Experience driving programs with C-level sponsors, architects and procurement."
        self.assertIsNotNone(ev.MENTIONS_SPONSORSHIP.search(s))        # JS4 R1 is fooled
        self.assertIsNone(el.SPONSOR_V2.search(s))
        self.assertEqual(el.check_sponsorship_v2({"value": "does_not_say", "quote": ""}, s)["status"], "verified")

    def test_real_false_friends_found_before_the_run(self):
        biz = ("Align with executives on business challenges and gain sponsorship for enterprise wide deployments "
               "for a suite of products")                                    # real Figma AE sentence
        runon = biz + " " + "x " * 600 + "This is not a remote role."     # Greenhouse text without sentence breaks
        self.assertIsNone(el.sponsorship_rule_v2(biz))
        self.assertIsNone(el.sponsorship_rule_v2(runon))
        self.assertEqual(el.sponsorship_rule_v2("We are unable to sponsor H-1B visas."), "does_not_sponsor")
        self.assertEqual(el.sponsorship_rule_v2("Visa sponsorship is available for this role."), "sponsors")

    def test_without_sponsorship_is_does_not_sponsor(self):
        s = "Candidates must be authorized to work in the US without the need for visa sponsorship now or in the future."
        self.assertEqual(ev.sponsorship_rule(s), "sponsors")             # JS4's rule is fooled: no "without"
        self.assertEqual(el.sponsorship_rule_v2(s), "does_not_sponsor")
        u = "Candidates must be authorized to work in the U.S. without visa sponsorship."
        self.assertEqual(el.check_sponsorship_v2({"value": "does_not_sponsor", "quote": u}, "We build. " + u)["status"], "verified")
        self.assertEqual(el.sponsorship_rule_v2("You must be authorized to work in the United States."), "requires_authorization")


class Decide(unittest.TestCase):
    TEXT = "You will build data pipelines in Python and SQL. " * 10

    def post(self, board="greenhouse:figma", loc="New York, NY", text=TEXT):
        return {"id": f"{board}:1", "board": board, "title": "Data Engineer", "location": loc, "url": "u",
                "content_text": text}

    def reading(self, sp="does_not_say", quote=""):
        return {"remote": {"value": "not_stated", "quote": ""}, "sponsorship": {"value": sp, "quote": quote},
                "pay": {"min": None, "max": None, "currency": None, "quote": ""}}

    def test_order_and_outcomes(self):
        keep = {"verdict": "keep", "score": 8}
        live = {"label": "live", "status": 200, "url": "u"}
        self.assertEqual(el.decide(self.post("ashby:snowflake"), {}, keep, live, self.reading())["decision"], "skip")
        self.assertEqual(el.decide(self.post(), {}, {"verdict": "reject"}, live, self.reading())["decision"], "skip")
        self.assertEqual(el.decide(self.post(loc="London"), {}, keep, live, self.reading())["rule"], "APPROVAL 5: outside the United States")
        self.assertEqual(el.decide(self.post(), {}, keep, {**live, "label": "gone", "status": 404}, self.reading())["rule"], "APPROVAL 5: dead")
        self.assertEqual(el.decide(self.post(), {}, keep, {**live, "label": "error", "status": 503}, self.reading())["decision"], "defer")
        self.assertEqual(el.decide(self.post(), {}, keep, live, None)["decision"], "defer")
        self.assertEqual(el.decide(self.post(loc="Remote"), {}, keep, live, self.reading())["rule"], "APPROVAL 7.2: location cannot be placed")
        must = self.TEXT + " You must be a U.S. citizen."
        self.assertEqual(el.decide(self.post(text=must), {}, keep, live, self.reading())["decision"], "escalate")
        no_sp = self.TEXT + " We are unable to sponsor visas for this role."
        self.assertEqual(el.decide(self.post(text=no_sp), {}, keep, live,
                                   self.reading("does_not_sponsor", "We are unable to sponsor visas for this role."))["rule"],
                         "APPROVAL 5: does not sponsor")
        r = el.decide(self.post(text=no_sp), {}, keep, live, self.reading("does_not_say"))      # Claude missed it
        self.assertEqual(r["decision"], "refuse")
        self.assertEqual(el.decide(self.post(), {}, keep, live, self.reading())["decision"], "eligible")
        short = el.decide(self.post(text="Data role."), {}, {"verdict": "cannot_tell", "score": 0}, live, None)
        self.assertEqual(short["decision"], "defer")            # never "skip": that would be JS3's WV3


if __name__ == "__main__":
    unittest.main()
