"""Checks C1 to C6 (PLAN.md section 6). Traps from my Day 0 data (SEEDED, run 20261125T204144Z) and CONSTRUCTED texts."""
import unittest
from pathlib import Path

from agent4 import checks, common, source
from agent4.watcher import classify_lookup

DAY0 = common.ROOT / "evidence" / "raw"
S, U, CT = checks.SUPPORTED, checks.UNSUPPORTED, checks.CANNOT_TELL


def ramp():
    jobs, raws = source.parse_list("ashby", (DAY0 / "20261125T204144Z-ashby-ramp-a1.json").read_bytes())
    return jobs, raws


class C1Listed(unittest.TestCase):
    def test_lookup_rules(self):
        self.assertEqual(classify_lookup(404, b"", "5")[0], "gone")
        self.assertEqual(classify_lookup(200, b'{"id": 5}', "5")[0], "listed")
        self.assertEqual(classify_lookup(200, b'{"id": 6}', "5")[0], CT)   # a 200 for another posting is not proof
        self.assertEqual(classify_lookup(200, b"<html>", "5")[0], CT)
        self.assertEqual(classify_lookup("timeout", None, "5")[0], CT)
        self.assertEqual(classify_lookup(429, b"", "5")[0], CT)

    def test_ashby_is_never_gone(self):
        self.assertEqual(checks.c1_listed("ashby", False, None)["result"], CT)
        self.assertEqual(checks.c1_listed("ashby", True, None)["result"], S)
        self.assertEqual(checks.c1_listed("greenhouse", True, {"status": "gone", "url": "u", "reason": ""})["result"], U)


class C2New(unittest.TestCase):
    def test_board_that_failed_last_time_proves_nothing_new(self):
        self.assertEqual(checks.c2_new("k", False, "failed", None, None)["result"], CT)

    def test_labels_from_the_source_date(self):
        self.assertIn("newly published", checks.c2_new("k", False, "checked", "2026-12-04T00:00:00Z", "2026-11-25T20:41:44Z")["label"])
        self.assertIn("published earlier", checks.c2_new("k", False, "checked", "2026-11-01T00:00:00Z", "2026-11-25T20:41:44Z")["label"])
        self.assertIn("unknown", checks.c2_new("k", False, "checked", None, "2026-11-25T20:41:44Z")["label"])
        self.assertEqual(checks.c2_new("k", True, "checked", None, None)["result"], U)


class C3RemoteAndLocation(unittest.TestCase):
    def test_day0_ramp_fields_disagree_in_142_of_183(self):
        jobs, raws = ramp()
        dis = [j for j in jobs if source.workplace("ashby", raws[j["id"]], j["location"]["name"])[2]]
        self.assertEqual((len(jobs), len(dis)), (183, 142))
        j = dis[0]
        value, read, d = source.workplace("ashby", raws[j["id"]], j["location"]["name"])
        r = checks.c3_remote({"value": "hybrid", "quote": ""}, value, read, d)
        self.assertEqual(r["result"], CT)  # even a Claude answer that agrees with one field is not supported

    def test_greenhouse_has_no_field_so_remote_needs_the_location(self):
        self.assertEqual(source.workplace("greenhouse", {}, "Palo Alto, CA, US")[0], None)
        self.assertEqual(source.workplace("greenhouse", {}, "Remote, US")[0], "remote")
        self.assertEqual(checks.c3_remote({"value": "remote", "quote": ""}, None, "none", None)["result"], CT)

    def test_not_stated_is_unsupported_when_the_field_states_it(self):
        self.assertEqual(checks.c3_remote({"value": "not stated", "quote": ""}, "on-site", "workplaceType", None)["result"], U)

    def test_ca_alone_is_cannot_tell(self):
        self.assertEqual(checks.c3_location({"value": "Toronto, Canada", "quote": ""}, "Toronto, CA")["result"], CT)
        self.assertEqual(checks.c3_location({"value": "Los Angeles, California", "quote": ""}, "Los Angeles, CA, US")["result"], S)
        self.assertEqual(checks.c3_location({"value": "Berlin", "quote": ""}, "Los Angeles, CA, US")["result"], U)
        # Found by review on 2026-12-06: one shared word ("San", "New") must not be enough
        self.assertEqual(checks.c3_location({"value": "San Diego, CA", "quote": ""}, "San Francisco, CA • New York, NY • United States")["result"], U)
        self.assertEqual(checks.c3_location({"value": "Seattle, WA; New York, NY", "quote": ""}, "New York, NY (HQ) (USA)")["result"], U)
        self.assertEqual(checks.c3_location({"value": "San Francisco, CA; New York, NY", "quote": ""}, "San Francisco, CA • New York, NY • United States")["result"], S)


class C4Sponsorship(unittest.TestCase):
    def test_clear_statements(self):
        t = "Great team. This role is not eligible for immigration sponsorship. Apply now."
        self.assertEqual(checks.c4_sponsorship({"value": "not offered", "quote": "This role is not eligible for immigration sponsorship."}, t)["result"], S)
        self.assertEqual(checks.c4_sponsorship({"value": "not stated", "quote": ""}, t)["result"], U)
        self.assertEqual(checks.c4_sponsorship({"value": "offered", "quote": "This role is not eligible for immigration sponsorship."}, t)["result"], U)

    def test_conditional_is_cannot_tell(self):
        t = "We may provide visa sponsorship for this role in some cases."
        self.assertEqual(checks.c4_sponsorship({"value": "offered", "quote": t}, t)["result"], CT)

    def test_work_authorization_is_not_sponsorship(self):
        t = "You must be authorized to work in the United States."
        self.assertEqual(checks.c4_sponsorship({"value": "not stated", "quote": ""}, t)["result"], S)
        self.assertEqual(checks.c4_work_authorization({"value": "required", "quote": t}, t)["result"], S)
        self.assertEqual(checks.c4_work_authorization({"value": "not stated", "quote": ""}, t)["result"], U)

    def test_executive_sponsor_is_a_false_friend(self):
        t = "You will work with an executive sponsor on each launch."
        self.assertEqual(checks.sponsorship_in_text(t)[0], "not stated")

    def test_a_quote_that_is_not_in_the_text_fails(self):
        self.assertEqual(checks.c4_sponsorship({"value": "offered", "quote": "We sponsor visas."}, "Nothing here.")["result"], U)


class C5Pay(unittest.TestCase):
    def test_day0_ramp_dollar_amounts_are_benefits_not_pay(self):
        jobs, raws = ramp()
        top = next(j for j in jobs if j["id"] == "34413f8d-26bf-4bbc-8ade-eb309a0e2245")
        text = checks.posting_text(top)
        self.assertIn("$10,000", text)
        self.assertEqual(source.structured_pay("ashby", raws[top["id"]]), [])  # Day 0 was fetched without compensation
        self.assertEqual(checks.c5_pay({"value": "not stated", "quote": ""}, text, [])["result"], S)
        fert = next(s for s in checks.sentences(text) if "$10,000" in s)
        r = checks.c5_pay({"value": {"min": 10000, "max": 10000, "currency": "USD", "period": "year"}, "quote": fert}, text, [])
        self.assertEqual(r["result"], U)

    def test_structured_field_wins(self):
        st = [{"min": 211400, "max": 290600, "currency": "USD", "period": "year", "field": "compensation.summaryComponents"}]
        ok = {"value": {"min": 211400, "max": 290600, "currency": "USD", "period": "year"}, "quote": ""}
        self.assertEqual(checks.c5_pay(ok, "", st)["result"], S)
        wrong_period = {"value": {"min": 211400, "max": 290600, "currency": "USD", "period": "hour"}, "quote": ""}
        self.assertEqual(checks.c5_pay(wrong_period, "", st)["result"], U)
        self.assertEqual(checks.c5_pay({"value": "not stated", "quote": ""}, "", st)["result"], U)

    def test_text_pay_needs_numbers_and_period(self):
        t = "The base salary range for this role is $150,000 - $190,000 per year."
        claim = {"value": {"min": 150000, "max": 190000, "currency": "USD", "period": "year"}, "quote": t}
        self.assertEqual(checks.c5_pay(claim, t, [])["result"], S)
        t2 = "The base salary range for this role is $150,000 - $190,000."
        self.assertEqual(checks.c5_pay({**claim, "quote": t2}, t2, [])["result"], CT)
        self.assertEqual(checks.c5_pay({"value": "not stated", "quote": ""}, t, [])["result"], U)

    def test_greenhouse_pay_ranges_from_the_lookup(self):
        body = b'{"id": 1, "pay_input_ranges": [{"min_cents": 15000000, "max_cents": 19000000, "currency_type": "USD", "title": "Base"}]}'
        st = source.structured_pay("greenhouse", {}, body)
        self.assertEqual((st[0]["min"], st[0]["max"], st[0]["period"]), (150000, 190000, "year"))


class C6Summary(unittest.TestCase):
    def setUp(self):
        self.rec = {n: i + 1 for i, n in enumerate(checks.COUNT_NAMES)}
        self.par = " ".join(f"{self.rec[n]} {p}." for n, p in checks.COUNT_NAMES.items())

    def test_exact_summary_passes(self):
        self.assertEqual(checks.c6_summary({"counts": dict(self.rec), "paragraph": self.par}, self.rec), (True, []))

    def test_42_in_the_trace_99_in_the_claim(self):
        bad = dict(self.rec, listed=99)
        rec = dict(self.rec, listed=42)
        ok, problems = checks.c6_summary({"counts": bad, "paragraph": ""}, rec)
        self.assertFalse(ok)
        self.assertIn("listed: the summary says 99, recomputed from the trace and memory 42", problems)

    def test_swapped_numbers_in_the_paragraph_fail(self):
        par = self.par.replace(f"{self.rec['new']} new.", "X").replace(f"{self.rec['gone']} gone.", f"{self.rec['new']} gone.")
        par = par.replace("X", f"{self.rec['gone']} new.")
        self.assertFalse(checks.c6_summary({"counts": dict(self.rec), "paragraph": par}, self.rec)[0])

    def test_missing_extra_and_stray_numbers_fail(self):
        c = dict(self.rec)
        c.pop("gone")
        c["applied"] = 1
        ok, problems = checks.c6_summary({"counts": c, "paragraph": "Seen on 2026 boards."}, self.rec)
        self.assertFalse(ok)
        self.assertTrue(any("missing counts: gone" in p for p in problems))
        self.assertTrue(any("unexpected counts: applied" in p for p in problems))
        self.assertTrue(any("no count name after it" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
