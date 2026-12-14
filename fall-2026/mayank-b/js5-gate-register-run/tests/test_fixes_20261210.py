"""Written BEFORE the fixes Mayank asked for on 2026-12-10 ("fix H-1B gap now"; "NYC jobs are fine as
relocation is fine"). Run once against the unfixed code (expected to fail), then the fix, then again."""
from __future__ import annotations

import unittest

from tests.test_rules import BODY, decide, post  # noqa: E402


class FixTests(unittest.TestCase):
    def test_h1b_does_not_sponsor(self):
        for s in ("We do not sponsor H-1B visas.", "We are unable to provide H-1B sponsorship.", "No H1B sponsorship is available."):
            self.assertEqual(decide(post(text=BODY + s))["rule"], "5-no-sponsorship", s)

    def test_no_visa_sponsorship_is_not_mixed(self):
        """Added 2026-12-10 after the first post-fix run: 'No H1B sponsorship is available' read as 'mixed', because the
        positive pattern '(visa|h-1b) sponsorship is available' also matches inside the negative sentence (JS4 rules)."""
        self.assertEqual(decide(post(text=BODY + "No visa sponsorship is available."))["rule"], "5-no-sponsorship")

    def test_h1b_sponsors_is_unverified(self):
        self.assertEqual(decide(post(text=BODY + "H-1B sponsorship is available."))["rule"], "5-sponsorship-unverified")

    def test_notion_style_new_york_passes(self):
        for loc in ("New York, New York", "New York, NY"):
            r = decide(post(location=loc), {"workplaceType": "Hybrid", "isRemote": False}, ats="ashby")
            self.assertEqual(r["filter"]["location_status"], "pass", loc)

    def test_notion_style_sf_and_boston_pass(self):
        for loc in ("San Francisco, California", "Boston, Massachusetts"):
            r = decide(post(location=loc), {"workplaceType": "Hybrid", "isRemote": False}, ats="ashby")
            self.assertEqual(r["filter"]["location_status"], "pass", loc)

    def test_other_new_york_places_still_fail(self):
        for loc in ("New York Mills, Minnesota", "York, UK", "Newark, New Jersey"):
            self.assertEqual(decide(post(location=loc))["filter"]["location_status"], "fail", loc)


class TimestampTests(unittest.TestCase):
    """Mayank, 2026-12-10 (third exchange): a timestamp-only change must not void an approval; a real edit must."""
    def setUp(self):
        from tests.helpers import FakeFetch, T0, approve, gh_job, make_proposal, sandbox
        self.FakeFetch, self.T0, self.approve = FakeFetch, T0, approve
        self.root = sandbox()
        self.jobs = [gh_job(201), gh_job(202)]
        self.p = make_proposal(self.root, self.jobs)

    def _exec(self, jobs):
        from datetime import timedelta
        from js5 import execute as ex
        return ex.execute(self.root, self.approve(self.p), self.p, self.T0 + timedelta(hours=1),
                          self.FakeFetch({str(j["id"]): j for j in jobs}), self.root / "runs" / "t", allow_simulated=True)

    def test_bulk_timestamp_touch_does_not_void(self):
        touched = [{**j, "updated_at": "2026-12-01T13:29:50-05:00"} for j in self.jobs]
        r = self._exec(touched)
        self.assertEqual(r["outcome"], "written", r.get("reasons"))

    def test_text_edit_still_voids(self):
        edited = [self.jobs[0], {**self.jobs[1], "content": "&lt;p&gt;Different text.&lt;/p&gt;"}]
        r = self._exec(edited)
        self.assertEqual(r["outcome"], "refused")
        self.assertEqual({(c["id"], c["field"]) for c in r["changes"]}, {("202", "text_sha256"), ("202", "raw_sha256")})   # raw_sha256 since 2026-12-14 (finding 5)


if __name__ == "__main__":
    unittest.main()
