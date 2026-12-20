# seeded_valid_test_approval

**TEST/SEEDED DEMO: synthetic TEST approval record and a seeded clock; not a human approval.**

SEEDED: the bundled Nov-30 evidence with a TEST clock (2026-12-01T12:00:00Z, 43 h after the liveness run), so the evidence counts as fresh by construction. This is not an observation that the postings are open today. A TEST approval record acknowledges every flag; the first run writes the TEST shortlist, the replay is refused by rule 14.

- run at `2026-12-01T13:00:00Z` (first run): **approve**, valid record, decision approve; wrote stripe:8224915, stripe:8243617
- run at `2026-12-01T13:00:00Z` (same approval replayed): **refused_by_gate**, rules failed: 14

Files: `proposal.json`, `approvals/`, `audit.jsonl`, `trace.json`, `approved_shortlist.json`.
