"""The 18 claims Day 1 got wrong, the 3 export-control postings, and S12's check 8 (PLAN.md
section 10, entry A, 2026-12-05).

The postings and Day 1's claims are LIVE data, copied unchanged from the committed Day 1 run
into tests/fixtures/day1-absence-cases.json. Nothing here touches the network or runs/.
"""
import json
import unittest
from pathlib import Path

import helpers
import claims as C
import s12_checks as S

FIX = json.loads((Path(__file__).parent / "fixtures" / "day1-absence-cases.json").read_text(encoding="utf-8"))
ATS = {"anthropic": "greenhouse", "openai": "ashby"}
DOCS = {b: {"jobs": FIX["jobs"][b]} for b in ATS}
INDEX = {f"{b}:{j['id']}": (b, i) for b in ATS for i, j in enumerate(FIX["jobs"][b])}
KNOWN = FIX["known_incorrect_day1"]


def key_starting(prefix):
    return next(k for k in INDEX if k.startswith(prefix))


def job(key):
    b, i = INDEX[key]
    return FIX["jobs"][b][i]


def new_claim(key, kind):
    b, i = INDEX[key]
    found = [c for c in C.field_claims(b, ATS[b], DOCS[b], i, "raw.json", "sha") if c["type"] == kind]
    return found[0] if found else None


def evidence_holds(key, claim):
    return C.check(DOCS[INDEX[key][0]], "sha", claim) == ""


class TheEighteenDay1Errors(unittest.TestCase):
    def test_there_are_fourteen_pay_and_four_remote(self):
        self.assertEqual(sorted((k["type"], k["posting_key"].split(":")[0]) for k in KNOWN).count(("pay", "anthropic")), 14)
        self.assertEqual(sorted((k["type"], k["posting_key"].split(":")[0]) for k in KNOWN).count(("remote", "openai")), 4)

    def test_each_one_now_gets_the_right_status_with_evidence_that_holds(self):
        for k in KNOWN:
            with self.subTest(k["posting_key"]):
                c = new_claim(k["posting_key"], k["type"])
                self.assertEqual(c["status"], k["correct_status"])
                self.assertTrue(evidence_holds(k["posting_key"], c))

    def test_pay_keeps_the_currency_exactly_as_written(self):
        for k in (k for k in KNOWN if k["type"] == "pay"):
            with self.subTest(k["posting_key"]):
                c = new_claim(k["posting_key"], "pay")
                low, high, code = (i["excerpt"] for i in c["evidence"]["items"])
                self.assertEqual(c["value"], f"{low} – {high} {code}")          # no conversion, nothing reformatted
                self.assertIn(code, ("GBP", "EUR"))
                self.assertEqual(low[0], {"GBP": "£", "EUR": "€"}[code])

    def test_a_dollar_sign_is_not_taken_to_mean_usd(self):
        self.assertEqual(new_claim("anthropic:5391499008", "pay")["value"], "$420,000 – $495,000 CAD")
        self.assertEqual(new_claim("anthropic:5456619008", "pay")["value"], "$190,000 – $230,000 USD")

    def test_a_posting_without_a_pay_range_is_still_not_stated(self):
        k = next(k for k, r in FIX["roles"].items() if r.startswith("control: no pay-range block"))
        self.assertEqual(new_claim(k, "pay")["status"], "not stated")

    def test_remote_in_a_location_field_is_stated_and_cites_that_field(self):
        for k in (k for k in KNOWN if k["type"] == "remote" and k["correct_status"] == "stated"):
            with self.subTest(k["posting_key"]):
                c = new_claim(k["posting_key"], "remote")
                self.assertTrue(all("location" in i["json_path"] and "Remote" in i["excerpt"] for i in c["evidence"]["items"]))

    def test_remote_only_in_the_description_is_unclear_never_remote(self):
        c = new_claim(key_starting("openai:9635775d"), "remote")
        self.assertEqual(c["status"], "unclear")
        self.assertIn("may not be about this role", c["value"])

    def test_s12_check_8_finds_17_contradictions_and_1_unverified_in_day1s_own_claims(self):
        verdicts = {}
        for k in KNOWN:
            day1 = next(c for c in FIX["day1_claims"] if c["posting_key"] == k["posting_key"] and c["type"] == k["type"])
            self.assertEqual(day1["status"], "not stated")                     # what Day 1 actually wrote
            verdicts[k["posting_key"]] = S.negative_check(job(k["posting_key"]), day1)[0]
        self.assertEqual(sorted(verdicts.values()).count("contradicted"), 17)
        self.assertEqual(verdicts[key_starting("openai:9635775d")], "unverified")  # text only: ambiguous, so not an error

    def test_s12_check_8_finds_no_contradiction_in_the_corrected_claims(self):
        for k in INDEX:
            for kind in ("pay", "remote", "sponsorship"):
                c = new_claim(k, kind)
                if c and c["status"] == "not stated":
                    with self.subTest(k, kind=kind):
                        self.assertNotEqual(S.negative_check(job(k), c)[0], "contradicted")


class ExportControlIsKeptSeparate(unittest.TestCase):
    THREE = ("openai:0cbc1196", "openai:343d9176", "openai:5d258f2f")

    def test_the_three_get_their_own_claim_and_an_unclear_sponsorship_claim(self):
        for p in self.THREE:
            with self.subTest(p):
                k = key_starting(p)
                ex, sp = new_claim(k, "export_control"), new_claim(k, "sponsorship")
                self.assertEqual(ex["status"], "stated")
                self.assertIn("candidates", ex["evidence"]["items"][0]["excerpt"])
                self.assertEqual(sp["status"], "unclear")
                self.assertTrue(evidence_holds(k, ex) and evidence_holds(k, sp))

    def test_export_control_is_never_counted_as_visa_or_work_authorization_wording(self):
        for p in self.THREE:
            self.assertIsNone(C.SPONSOR_RE.search(job(key_starting(p))["descriptionHtml"]))
            self.assertNotEqual(new_claim(key_starting(p), "sponsorship")["status"], "stated")

    def test_export_controlled_environments_describes_the_work_not_eligibility(self):
        k = key_starting("openai:f68233de")
        self.assertIsNone(new_claim(k, "export_control"))
        sp = new_claim(k, "sponsorship")
        self.assertEqual(sp["status"], "not stated")
        self.assertEqual(S.negative_check(job(k), sp)[0], "unverified")      # S12 lists it for a person to read


class AmbiguousIsUnverifiedNotAnError(unittest.TestCase):
    def test_a_revenue_target_is_not_pay(self):
        k = key_starting("openai:0a1722e3")
        pay = new_claim(k, "pay")
        self.assertEqual(pay["status"], "not stated")
        self.assertEqual(S.negative_check(job(k), pay)[0], "unverified")

    def test_executive_sponsors_is_not_visa_sponsorship(self):
        k = key_starting("openai:0ec48064")
        sp = new_claim(k, "sponsorship")
        self.assertEqual(sp["status"], "not stated")
        self.assertEqual(S.negative_check(job(k), sp)[0], "holds")


class TheFixtureIsDay1sData(unittest.TestCase):
    @unittest.skipUnless((helpers.ROOT / "runs" / "day1-2026-12-05").is_dir(), "runs/ is not in this copy")
    def test_every_fixture_posting_equals_the_committed_raw_listing(self):
        for b, src in FIX["source"].items():
            raw = (helpers.ROOT / src["raw_file"]).read_bytes()
            self.assertEqual(S.sha(raw), src["raw_sha256"])
            by_id = {str(j["id"]): j for j in json.loads(raw)["jobs"]}
            for j in FIX["jobs"][b]:
                self.assertEqual(j, by_id[str(j["id"])])


if __name__ == "__main__":
    unittest.main()
