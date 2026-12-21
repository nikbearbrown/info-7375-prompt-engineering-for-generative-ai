"""FINAL PROJECT: my 5 deliberate failure cases (eval/failure_cases.md, commit 3ae1d65), written BEFORE these tests.
Each test feeds the case through the real code path (liveness check -> gate, or report -> claim check) and asserts
MY expected answer. The code under test is the JS5 code, copied unchanged; a failing test here is a finding."""
import io, json, os, tempfile, unittest, urllib.error
from pathlib import Path
from datetime import datetime, timedelta, timezone
from js4 import liveness
from js5 import gate, claimcheck

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 21, 8, 0, tzinfo=IST)
T = lambda d: d.isoformat(timespec="seconds")
SCOPE = ["greenhouse:klaviyo", "greenhouse:datadog", "greenhouse:stripe", "greenhouse:lyft", "lever:palantir"]
A, B = "greenhouse:stripe:111", "greenhouse:stripe:222"


def prop(*ids):
    return {"run": "fc", "run_date": "2026-12-21", "scope": SCOPE,
            "postings": [{"id": i, "title": "Data Analyst", "location": "New York", "text": "SQL and Python. Pay $90,000."} for i in ids]}


class _Resp:
    """What js4/fetch.py returns: .status and .body (a 404 is a response, not an exception)."""
    def __init__(self, status, body=b""): self.status, self.body = status, body


def fetch_404(url, timeout): return _Resp(404)
def fetch_neterr(url, timeout): raise urllib.error.URLError("network unreachable (deliberate)")
def fetch_ok(url, timeout): return _Resp(200, json.dumps({"id": url.rstrip("/").split("/")[-1]}).encode())


def live_records(fetch_for):
    """The real liveness.check_all, one id at a time, with a deliberate fetcher per id; times pinned to NOW-10min."""
    recs = {}
    for pid, f in fetch_for.items():
        r = liveness.check_all([pid], f, 5)[0]; r["at"] = T(NOW - timedelta(minutes=10)); recs[pid] = r
    return recs


class MyFailureCases(unittest.TestCase):
    def setUp(self):
        self.p = prop(A, B); self.appr = gate.approve(self.p, "Anisha", T(NOW - timedelta(hours=1)))

    def test_case1_closed_job_404_REFUSE(self):          # my answer: "REFUSE the shortlist."
        live = live_records({A: fetch_ok, B: fetch_404})
        self.assertEqual(live[B]["result"], "gone")
        self.assertEqual(gate.decide(self.p, self.appr, live, set(), T(NOW))["decision"], "REFUSE")

    def test_case2_network_error_DEFER(self):            # my answer: "DEFER until the job can be checked again."
        live = live_records({A: fetch_ok, B: fetch_neterr})
        self.assertNotIn(live[B]["result"], ("live", "gone"))
        self.assertEqual(gate.decide(self.p, self.appr, live, set(), T(NOW))["decision"], "DEFER")

    def test_case3_approval_25h_old_REFUSE(self):        # my answer: "REFUSE and ask for fresh approval."
        old = gate.approve(self.p, "Anisha", T(NOW - timedelta(hours=25)))
        live = live_records({A: fetch_ok, B: fetch_ok})
        d = gate.decide(self.p, old, live, set(), T(NOW))
        self.assertEqual(d["decision"], "REFUSE"); self.assertTrue(any("expired" in r for r in d["reasons"]["refuse"]))

    def test_case4_changed_location_or_requirement_REFUSE(self):   # my answer: "REFUSE because the fingerprint no longer matches."
        live = live_records({A: fetch_ok, B: fetch_ok})
        for field, val in (("location", "Toronto"), ("text", "SQL and Python. 5+ years required. Pay $90,000.")):
            changed = prop(A, B); changed["postings"][1][field] = val
            d = gate.decide(changed, self.appr, live, set(), T(NOW))
            self.assertEqual(d["decision"], "REFUSE", field); self.assertTrue(any("fingerprint" in r for r in d["reasons"]["refuse"]))

    def test_case5_report_says_live_but_record_404_CONTRADICTED(self):   # my answer: "Flag the claim as contradicted."
        live = live_records({A: fetch_ok, B: fetch_404})
        with tempfile.TemporaryDirectory() as d:
            pp, lp = os.path.join(d, "proposal.json"), os.path.join(d, "live.json")
            Path(pp).write_text(json.dumps(self.p)); Path(lp).write_text(json.dumps(list(live.values())))
            claim = {"id": "C1", "text": "both shortlisted jobs are live", "kind": "all_live", "proposal": pp, "live_records": lp,
                     "as_of": T(NOW - timedelta(minutes=10))}
            verdict, _, why = claimcheck.check(claim, now=NOW)
        self.assertEqual(verdict, "CONTRADICTED"); self.assertIn(B, why)


if __name__ == "__main__": unittest.main()
