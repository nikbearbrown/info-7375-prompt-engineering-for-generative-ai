"""Boundary tests for the single-posting URL form (CONTRACT.md v0.13 item 1, GATE.md v0.4 §5),
in the style of GATE.md §7: one row per case, the exact input, the predicted result and why.
Predicted 2026-11-27, written before they were run.

Run against agent/policy.py through agent/tool_layer.py, with the network patched shut as in
test_boundary.py: an allowed URL reaches the patched opener and nothing else; a refused URL
must not reach it. Every id here is constructed.

| ID | Case | Exact input | Predicted result | Why |
|---|---|---|---|---|
| L01 | The form itself | https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1234567 | Allowed; one request reaches the opener | Configured Greenhouse board, digits-only id, no query (v0.13 item 1) |
| L02 | Explicit default port | https://boards-api.greenhouse.io:443/v1/boards/stripe/jobs/1234567 | Allowed | :443 is the default port, as for the board form (decision 2026-11-06) |
| L03 | Query string | .../jobs/1234567?content=true | Refused, form | No query string on the lookup form |
| L04 | Empty query | .../jobs/1234567? | Refused, form | "No query string" means no "?" at all |
| L05 | Empty fragment | .../jobs/1234567# | Refused, form | A fragment is not part of the form, even an empty one |
| L06 | Letters in the id | .../jobs/12a4567 | Refused, form | The id is digits only |
| L07 | Negative id | .../jobs/-1234567 | Refused, form | "-" is not a digit |
| L08 | Encoded digits | .../jobs/%31%32%33 | Refused, form | Percent-encoding is not digits |
| L09 | Non-ASCII digits | .../jobs/１２３ (fullwidth) | Refused, form | The URL must be printable ASCII; [0-9] is ASCII only |
| L10 | Trailing slash | .../jobs/1234567/ | Refused, form | The path must match the form whole |
| L11 | Dot segments | .../stripe/jobs/../jobs/1234567 | Refused, form | No ".." can reach the server's path |
| L12 | Unconfigured board | https://boards-api.greenhouse.io/v1/boards/notconfigured/jobs/1234567 | Refused, board | Configured Greenhouse boards only |
| L13 | An Ashby board on the Greenhouse host | https://boards-api.greenhouse.io/v1/boards/notion/jobs/1234567 | Refused, board | notion is configured for api.ashbyhq.com, not for boards-api.greenhouse.io |
| L14 | Ashby per-posting on the API host | https://api.ashbyhq.com/posting-api/job-board/notion/<uuid> | Refused, form | Ashby has no lookup form (v0.13 item 3) |
| L15 | The Greenhouse shape on the Ashby host | https://api.ashbyhq.com/v1/boards/notion/jobs/1234567 | Refused, form | The lookup form exists for the Greenhouse host only |
| L16 | Ashby's public job page | https://jobs.ashbyhq.com/notion/<uuid> | Refused, host | jobs.ashbyhq.com is not on the allow-list (GATE.md §5) |
| L17 | Greenhouse's public job page | https://job-boards.greenhouse.io/stripe/jobs/1234567 | Refused, host | Not the API host |
| L18 | Right form, wrong scheme | http://boards-api.greenhouse.io/v1/boards/stripe/jobs/1234567 | Refused, scheme | https only |
| L19 | The board form is unchanged | https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true | Allowed | Adding the lookup form changes nothing for S1 |
"""

import unittest

from test_boundary import BoundaryCase, _FakeResponse

from agent import policy as P

GH = "https://boards-api.greenhouse.io/v1/boards"
UUID = "00000000-0000-4000-8000-000000000000"  # constructed


class LookupFormBoundaryTests(BoundaryCase):
    def assert_allowed(self, url):
        self.send.side_effect = None
        self.send.return_value = _FakeResponse()
        self.assertEqual(self.tools().fetch(url).status, 200)
        self.assertEqual(self.send.call_count, 1)

    def assert_refused(self, url, rule):
        refusal = self.assert_fetch_refused(url)
        self.assertIn(rule, refusal.rules)

    def test_L01_the_form(self):
        self.assert_allowed(f"{GH}/stripe/jobs/1234567")

    def test_L02_explicit_default_port(self):
        self.assert_allowed("https://boards-api.greenhouse.io:443/v1/boards/stripe/jobs/1234567")

    def test_L03_query_string(self):
        self.assert_refused(f"{GH}/stripe/jobs/1234567?content=true", P.R_FETCH_FORM)

    def test_L04_empty_query(self):
        self.assert_refused(f"{GH}/stripe/jobs/1234567?", P.R_FETCH_FORM)

    def test_L05_empty_fragment(self):
        self.assert_refused(f"{GH}/stripe/jobs/1234567#", P.R_FETCH_FORM)

    def test_L06_letters_in_the_id(self):
        self.assert_refused(f"{GH}/stripe/jobs/12a4567", P.R_FETCH_FORM)

    def test_L07_negative_id(self):
        self.assert_refused(f"{GH}/stripe/jobs/-1234567", P.R_FETCH_FORM)

    def test_L08_encoded_digits(self):
        self.assert_refused(f"{GH}/stripe/jobs/%31%32%33", P.R_FETCH_FORM)

    def test_L09_non_ascii_digits(self):
        self.assert_refused(f"{GH}/stripe/jobs/１２３", P.R_FETCH_FORM)

    def test_L10_trailing_slash(self):
        self.assert_refused(f"{GH}/stripe/jobs/1234567/", P.R_FETCH_FORM)

    def test_L11_dot_segments(self):
        self.assert_refused(f"{GH}/stripe/jobs/../jobs/1234567", P.R_FETCH_FORM)

    def test_L12_unconfigured_board(self):
        refusal = self.assert_fetch_refused(f"{GH}/notconfigured/jobs/1234567")
        self.assertEqual(refusal.rules, [P.R_FETCH_BOARD])

    def test_L13_ashby_board_on_the_greenhouse_host(self):
        refusal = self.assert_fetch_refused(f"{GH}/notion/jobs/1234567")
        self.assertEqual(refusal.rules, [P.R_FETCH_BOARD])

    def test_L14_ashby_per_posting_on_the_api_host(self):
        self.assert_refused(f"https://api.ashbyhq.com/posting-api/job-board/notion/{UUID}", P.R_FETCH_FORM)

    def test_L15_greenhouse_shape_on_the_ashby_host(self):
        self.assert_refused("https://api.ashbyhq.com/v1/boards/notion/jobs/1234567", P.R_FETCH_FORM)

    def test_L16_ashby_public_job_page(self):
        self.assert_refused(f"https://jobs.ashbyhq.com/notion/{UUID}", P.R_FETCH_HOST)

    def test_L17_greenhouse_public_job_page(self):
        self.assert_refused("https://job-boards.greenhouse.io/stripe/jobs/1234567", P.R_FETCH_HOST)

    def test_L18_wrong_scheme(self):
        refusal = self.assert_fetch_refused(f"http://boards-api.greenhouse.io/v1/boards/stripe/jobs/1234567")
        self.assertEqual(refusal.rules, [P.R_FETCH_SCHEME])

    def test_L19_board_form_unchanged(self):
        self.assert_allowed(f"{GH}/stripe/jobs?content=true")


if __name__ == "__main__":
    unittest.main()
