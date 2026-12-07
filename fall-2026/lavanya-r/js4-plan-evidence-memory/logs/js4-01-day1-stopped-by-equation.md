# Day 1, first attempt: stopped by the S3 edge check (2026-12-06 16:31 ET)

Command: `python3 -B -m agent.js4 day --replay runs/2026-11-24T220432Z-live --seeded`

Run folder: `runs/2026-12-06T213121Z-seeded` (kept as it was; the replay itself and the S1->S2 / S2->S3 checks passed).

Output, verbatim:

```text
STOP: memory edge check failed, nothing written (PLAN §4 S3): ashby/notion: equation gives 0, diff says live_after 172; ashby/openai: equation gives 0, diff says live_after 872; greenhouse/anthropic: equation gives 0, diff says live_after 632; greenhouse/databricks: equation gives 0, diff says live_after 890; lever/palantir: equation gives 0, diff says live_after 305; lever/zoox: equation gives 0, diff says live_after 246
```

**What it means:** PLAN v1's equation (`live_after = live_before − gone_from_live − to_unknown + new + reappeared + from_unknown`) has no term for a board's first observation. On the baseline, postings are recorded but deliberately not reported as "new", so 3,117 live postings came from nowhere and the check refused to write memory. That is the check doing its job (§5: halt). The plan's equation was incomplete, not the data.

**Change:** add a `baseline` term (postings recorded on a board's first observation). Test first (`test_baseline_balances`), then the code. PLAN.md gets a dated note in §10 (a later finding reopening an earlier decision); the v1 text stays in git.
