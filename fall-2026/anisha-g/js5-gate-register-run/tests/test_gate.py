"""The gate, tested against MY expected answers (eval/gate_scenarios.md, commit df8ba8f), written BEFORE js5/gate.py exists.
Each test quotes my answer. If the code disagrees with me, the test fails, and that is a finding."""
import unittest
from datetime import datetime, timedelta, timezone

ET = timezone(timedelta(hours=-5))
RUN = datetime(2026, 12, 13, 15, 52, tzinfo=ET)          # the 2026-12-13 run
T = lambda dt: dt.isoformat(timespec="seconds")
BOARDS = ["greenhouse:klaviyo", "greenhouse:datadog", "greenhouse:stripe", "greenhouse:lyft", "lever:palantir"]


def posting(n, **kw):
    p = {"id": f"greenhouse:stripe:{1000 + n}", "title": f"Data Analyst {n}", "location": "New York",
         "text": f"We are hiring a data analyst {n}. Pay: $90,000 - $110,000. Requirements: SQL, Python."}
    p.update(kw); return p


def proposal(n=3, **kw):
    return {"run": "dec13", "run_date": "2026-12-13", "scope": BOARDS, "postings": [posting(i, **kw) for i in range(1, n + 1)]}


def live_all(prop, at, result="live"):
    return {p["id"]: {"result": result, "at": T(at)} for p in prop["postings"]}


class TestMyScenarios(unittest.TestCase):
    def setUp(self):
        from js5 import gate
        self.g = gate
        self.prop = proposal()
        self.now = RUN + timedelta(hours=1)
        self.appr = gate.approve(self.prop, "Anisha", T(RUN + timedelta(minutes=50)))
        self.live = live_all(self.prop, self.now - timedelta(minutes=30))

    def decide(self, prop=None, appr=None, live=None, must_skip=(), now=None):
        return self.g.decide(prop or self.prop, appr or self.appr, live or self.live, set(must_skip), T(now or self.now))

    def test_1_all_rules_met_APPROVE(self):            # my answer: "APPROVE, all my rules are met."
        self.assertEqual(self.decide()["decision"], "APPROVE")

    def test_2_approved_by_claude_REFUSE(self):        # "REFUSE, only I can approve."
        a = self.g.approve(self.prop, "Claude", T(RUN + timedelta(minutes=50)))
        self.assertEqual(self.decide(appr=a)["decision"], "REFUSE")

    def test_3_approved_25h_ago_REFUSE(self):          # "REFUSE, approval expired after 24 hours."
        now = RUN + timedelta(hours=26)
        a = self.g.approve(self.prop, "Anisha", T(now - timedelta(hours=25)))
        self.assertEqual(self.decide(appr=a, live=live_all(self.prop, now - timedelta(minutes=30)), now=now)["decision"], "REFUSE")

    def test_4_location_changed_REFUSE(self):          # "REFUSE, location changed and fingerprint no longer matches."
        changed = proposal(); changed["postings"][0]["location"] = "Remote"
        self.assertEqual(self.decide(prop=changed)["decision"], "REFUSE")

    def test_5_only_whitespace_changed_APPROVE(self):  # "APPROVE, formatting changes do not matter."
        changed = proposal(); changed["postings"][0]["text"] = "We are  hiring a data analyst 1.\n\nPay: $90,000 - $110,000.   Requirements: SQL, Python. "
        self.assertEqual(self.decide(prop=changed)["decision"], "APPROVE")

    def test_6_posting_404_REFUSE(self):               # "REFUSE, the posting is closed"
        live = dict(self.live); pid = self.prop["postings"][0]["id"]; live[pid] = {"result": "gone", "at": T(self.now)}
        self.assertEqual(self.decide(live=live)["decision"], "REFUSE")

    def test_7_network_error_DEFER(self):              # "DEFER, live status could not be checked"
        live = dict(self.live); pid = self.prop["postings"][0]["id"]; live[pid] = {"result": "unknown", "at": T(self.now)}
        self.assertEqual(self.decide(live=live)["decision"], "DEFER")

    def test_8_live_check_3h_old_DEFER(self):          # "DEFER, needs a fresh live check."
        live = dict(self.live); pid = self.prop["postings"][0]["id"]; live[pid] = {"result": "live", "at": T(self.now - timedelta(hours=3))}
        self.assertEqual(self.decide(live=live)["decision"], "DEFER")

    def test_9_must_skip_on_shortlist_REFUSE(self):    # "REFUSE, contains a must-skip job."
        self.assertEqual(self.decide(must_skip={self.prop["postings"][1]["id"]})["decision"], "REFUSE")

    def test_10_work_authorization_ESCALATE(self):     # "ESCALATE, check with the university's international student office"
        changed = proposal(); changed["postings"][2]["text"] += " Candidates must be authorized to work in the US without sponsorship."
        a = self.g.approve(changed, "Anisha", T(RUN + timedelta(minutes=50)))
        r = self.decide(prop=changed, appr=a, live=live_all(changed, self.now - timedelta(minutes=30)))
        self.assertEqual(r["decision"], "ESCALATE")
        self.assertIn("international student office", r["escalate_to"])

    def test_11_eight_postings_6_to_8_DEFER(self):     # "DEFER, keep postings 6-8 pending for my next review."
        big = proposal(8); a = self.g.approve(big, "Anisha", T(RUN + timedelta(minutes=50)))
        r = self.decide(prop=big, appr=a, live=live_all(big, self.now - timedelta(minutes=30)))
        self.assertEqual(len(r["reviewed"]), 5)
        self.assertEqual(r["pending"], [p["id"] for p in big["postings"][5:]])
        self.assertTrue(all(r["status"][pid] == "DEFER" for pid in r["pending"]))
        self.assertNotIn("APPROVE", {r["status"][pid] for pid in r["pending"]})   # never auto-approved (APPROVAL.md §6)


class TestFingerprint(unittest.TestCase):           # APPROVAL.md §3
    def test_each_field_in_my_list_changes_the_fingerprint(self):
        from js5 import gate
        base = gate.fingerprint(proposal())
        for field, value in (("id", "greenhouse:stripe:9999"), ("title", "Senior Data Analyst"), ("location", "Remote"),
                             ("text", "Pay: $95,000. Requirements: SQL.")):
            p = proposal(); p["postings"][0][field] = value
            self.assertNotEqual(gate.fingerprint(p), base, field)
        p = proposal(); p["run_date"] = "2026-12-14"; self.assertNotEqual(gate.fingerprint(p), base)
        p = proposal(); p["scope"] = BOARDS[:4]; self.assertNotEqual(gate.fingerprint(p), base)

    def test_whitespace_does_not(self):
        from js5 import gate
        p = proposal(); p["postings"][0]["title"] = "  Data   Analyst 1 "
        self.assertEqual(gate.fingerprint(p), gate.fingerprint(proposal()))


if __name__ == "__main__": unittest.main()
