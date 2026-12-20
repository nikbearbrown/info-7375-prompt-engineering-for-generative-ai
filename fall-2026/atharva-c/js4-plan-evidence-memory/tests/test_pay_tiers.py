"""PLAN v1.3: pay claims list every tier with its label, and the check counts tiers in the source.
Written and committed BEFORE the code (agent.claims.extract_pay_tiers, agent.verify.check_pay_tiers).

Fixtures are short verbatim excerpts of real Day 2 postings (public text)."""

import json
import unittest
from pathlib import Path

from agent import claims as C
from agent import verify as V

AFFIRM = ("Base pay is part of a total compensation package.\n"
          " USA base pay range (CA, WA, NY, NJ, CT) per year: $130,000 - $180,000\n"
          " USA base pay range (all other U.S. states) per year: $115,000 - $165,000\n"
          "#LI-Remote\n")
ROBINHOOD = ("Base Pay Range: \n"
             " Zone 1 (Menlo Park, CA; New York, NY; Bellevue, WA; Washington, DC)\n"
             " $166,000 — $195,000 USD \n"
             " Zone 2 (Denver, CO; Westlake, TX; Chicago, IL)\n"
             " $147,000 — $172,000 USD \n"
             " Zone 3 (Lake Mary, FL; Clearwater, FL; Gainesville, FL)\n"
             " $130,000 — $152,000 USD \n")
WEALTHFRONT = "Estimated annual salary range: $150,000 - $189,000 plus equity and a discretionary bonus."

RUN = Path(__file__).resolve().parent.parent / "out" / "run-20261130-044309Z"


def tiers_claim(text):
    ts = C.extract_pay_tiers(text)
    return {"id": "x:pay", "kind": "pay", "uid": "x:1",
            "value": {"min": ts[0]["min"], "max": ts[0]["max"],
                      "tiers": [{k: t[k] for k in ("label", "min", "max", "quote")} for t in ts]},
            "quote": ts[0]["quote"]}


class Extract(unittest.TestCase):
    def test_affirm_two_labeled_tiers(self):
        ts = C.extract_pay_tiers(AFFIRM)
        self.assertEqual([(t["min"], t["max"]) for t in ts], [(130000, 180000), (115000, 165000)])
        self.assertEqual([t["label"] for t in ts], ["USA base pay range (CA, WA, NY, NJ, CT) per year",
                                                    "USA base pay range (all other U.S. states) per year"])

    def test_robinhood_label_on_line_above(self):
        ts = C.extract_pay_tiers(ROBINHOOD)
        self.assertEqual(len(ts), 3)
        self.assertEqual(ts[0]["label"], "Zone 1 (Menlo Park, CA; New York, NY; Bellevue, WA; Washington, DC)")
        self.assertEqual((ts[2]["min"], ts[2]["max"]), (130000, 152000))

    def test_single_tier(self):
        ts = C.extract_pay_tiers(WEALTHFRONT)
        self.assertEqual([(t["label"], t["min"], t["max"]) for t in ts],
                         [("Estimated annual salary range", 150000, 189000)])

    def test_labels_and_quotes_are_verbatim(self):
        for text in (AFFIRM, ROBINHOOD, WEALTHFRONT):
            for t in C.extract_pay_tiers(text):
                self.assertIn(t["label"], text)
                self.assertIn(t["quote"], text)

    def test_no_pay(self):
        self.assertEqual(C.extract_pay_tiers("Competitive salary."), [])


class TierCheck(unittest.TestCase):
    def test_full_claim_passes(self):
        self.assertEqual(V.check_pay_tiers(tiers_claim(AFFIRM), AFFIRM)["result"], "pass")
        self.assertEqual(V.check_pay_tiers(tiers_claim(ROBINHOOD), ROBINHOOD)["result"], "pass")

    def test_first_range_only_fails(self):
        # The v1.2 claim for affirm:8017340003: only the CA/WA/NY/NJ/CT tier.
        old = {"id": "x:pay", "kind": "pay", "value": {"min": 130000, "max": 180000},
               "quote": "$130,000 - $180,000"}
        self.assertEqual(V.check_pay(old, AFFIRM)["result"], "pass")            # what v1.2 checked
        r = V.check_pay_tiers(old, AFFIRM)
        self.assertEqual(r["result"], "fail")
        self.assertIn("1 of 2", r["why"])

    def test_dropped_tier_fails(self):
        c = tiers_claim(ROBINHOOD)
        c["value"]["tiers"] = c["value"]["tiers"][:2]
        self.assertEqual(V.check_pay_tiers(c, ROBINHOOD)["result"], "fail")

    def test_changed_tier_number_fails(self):
        c = tiers_claim(AFFIRM)
        c["value"]["tiers"][1]["min"] = 130000
        self.assertEqual(V.check_pay_tiers(c, AFFIRM)["result"], "fail")

    def test_swapped_labels_fail(self):
        c = tiers_claim(AFFIRM)
        t = c["value"]["tiers"]
        t[0]["label"], t[1]["label"] = t[1]["label"], t[0]["label"]
        self.assertEqual(V.check_pay_tiers(c, AFFIRM)["result"], "fail")

    def test_none_claim_with_no_range_passes(self):
        c = {"id": "x:pay", "kind": "pay", "value": None, "quote": None}
        self.assertEqual(V.check_pay_tiers(c, "Competitive salary.")["result"], "pass")


class RealDay2(unittest.TestCase):
    """On the saved Day 2 run: v1.2 pay claims fail the tier check on exactly the
    multi-tier postings; v1.3 claims rebuilt from the same raw files pass."""

    def test_before_and_after(self):
        from agent import paytiers
        res = paytiers.compare(RUN)
        self.assertEqual(res["shortlisted"], 16)
        self.assertEqual(res["v1_2_fail"], 12)
        self.assertEqual(res["v1_3_fail"], 0)


if __name__ == "__main__":
    unittest.main()
