"""verify v1.4: recount 'relisted' from every earlier run, not only the previous one.

Written 2026-12-07 after the Day 3 live run was WITHHELD (count:new 55 vs recount 56,
count:relisted 1 vs recount 0) and committed BEFORE the fix in agent/verify.py.
affirm:8012584003 was listed Nov 23, absent and 404 on Nov 30, listed again Dec 7.
"""

import json
import unittest
from pathlib import Path

from agent import verify as V

ROOT = Path(__file__).resolve().parents[1]
DAY3 = ROOT / "out/run-20261207-045410Z"
NOV30 = ROOT / "out/run-20261130-044309Z"
NOV23 = ROOT / "out/seeded-20261130-044216Z-of-run-20261123-185425Z"
OK = ["affirm", "robinhood", "wealthfront"]


def lv():
    return [json.loads(l) for l in (DAY3 / "liveness.jsonl").read_text().splitlines() if l.strip()]


class Relisted(unittest.TestCase):
    def test_one_run_back_cannot_see_a_relisting(self):
        rc = V.recount(DAY3, OK, str(NOV30), OK, lv())[0]
        self.assertEqual((rc["new"], rc["relisted"]), (56, 0))

    def test_all_earlier_runs_see_it(self):
        rc = V.recount(DAY3, OK, str(NOV30), OK, lv(), earlier=[(str(NOV23), OK)])[0]
        self.assertEqual((rc["new"], rc["relisted"]), (55, 1))

    def test_day3_claims_verify_with_earlier_runs(self):
        claims = json.loads((DAY3 / "claims.json").read_text())
        rows, _ = V.verify(DAY3, claims, [r for r in lv() if "uid" in r], str(NOV30), OK, OK, ROOT,
                           earlier=[(str(NOV23), OK)])
        self.assertEqual([r["id"] for r in rows if r["result"] == "fail"], [])


if __name__ == "__main__":
    unittest.main()
