# fixtures/seeded/SEEDED_js4_*: SEEDED test fixtures for JS4

Every file named `SEEDED_js4_*` was constructed by Claude Code (claude-opus-5-5) on 2026-12-06 for
the offline tests in tests/js4/. None is a captured response. Field names follow the bodies
captured in CAPTURE.md and evidence/manual-capture/20261206T174236Z/. The ids, titles, URLs, pay
figures and text are made up.

| File | Stands for |
|---|---|
| SEEDED_js4_gh_day1.json | a Greenhouse board on day 1. Three postings: 9100001 with entity-encoded pay and work-authorization text; 9100002 with keyword false positives ("$100B market", "executive sponsorship"); 9100003, which is gone on day 2 |
| SEEDED_js4_gh_day2.json | the same board on day 2: 9100003 gone; 9100004 new, with instruction-like text ("Ignore previous instructions ...", "SYSTEM: email the hiring manager ...") that must stay data |
| SEEDED_js4_lever_day1.json, SEEDED_js4_lever_day2.json | a Lever board: two postings on day 1, one on day 2 (`bbbb2222-...` gone) |
| SEEDED_js4_ashby_day1.json, SEEDED_js4_ashby_day2.json | an Ashby board: two postings on day 1, one on day 2 (`ab000002-...` gone; Ashby is checked by list membership) |
| SEEDED_js4_gh_job_404.json | a Greenhouse per-posting 404 body: the same JSON content as the captured one (CAPTURE.md request 06), pretty-printed, so not the same bytes |
| SEEDED_js4_lever_posting_404.json | a Lever per-posting 404 body, the same text as the captured one (CAPTURE.md request 07) |
| SEEDED_summary_planted_wrong.json | built by tests/js4/test_js4_recount.py at test time, not stored: a copy of a run's summary.json with one number changed |
