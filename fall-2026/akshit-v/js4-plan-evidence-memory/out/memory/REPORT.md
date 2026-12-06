# Memory: versions, a stale write refused, the two-day diff, and fresh-is-not-true

## Versions

| version | written by | based on | when (UTC) | entries | live |
|---|---|---|---|---|---|
| v1 | coordinator:S-1 | v0 | 2026-12-06T13:58:11.151+00:00 | 714 | 609 |
| v2 | coordinator:S8 | v1 | 2026-12-06T14:00:33.017+00:00 | 823 | 641 |

Every entry in v2 carries all four provenance fields (source_run, source_url, source_sha256, observed_at): **yes**.

## A stale write, refused

A run that read memory **v1** tried to write after the day-2 run had made **v2**.
- refused: **True**: stale write refused: state.json is at version 2, this write was based on version 1
- `state.json` byte-identical before and after: **True**; version still v2.
- The same refusal between two real processes, with the wrong version for comparison: `out/premortem/report.md`.

## The two-day diff (v1 = the 2026-11-24 run, v2 = the 2026-12-06 run)

| board | v1 status | v2 status | postings |
|---|---|---|---:|
| ashby:snowflake | (not in v1) | live | 77 |
| ashby:snowflake | absent_from_list | live | 3 |
| ashby:snowflake | live | absent_from_list | 52 |
| greenhouse:figma | (not in v1) | live | 6 |
| greenhouse:figma | live | absent_from_list | 10 |
| greenhouse:figma | live | gone | 10 |
| lever:spotify | (not in v1) | live | 26 |
| lever:spotify | absent_from_list | live | 2 |
| lever:spotify | live | absent_from_list | 10 |

Unchanged (same status in both): 627 postings.

## Fresh is not true

**10 postings memory v1 lists as live are gone:** each was in the 11-24 board list, and its own URL answered 404 on day 2. One, with every fact labeled by its source:

- `greenhouse:figma:5620034004` (Manager, Strategic Sales)
  - memory v1 says: `live` (evidence: board_list; run 20261125T023341Z; observed 2026-11-25T02:33:41+00:00; source https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true; sha256 b2e2299a2604…)
  - memory v2 says: `gone` (evidence: per_posting_get; run 20261206T135829Z; observed 2026-12-06T13:58:32+00:00; source https://boards-api.greenhouse.io/v1/boards/figma/jobs/5620034004; sha256 76fe0d64c21e…)

**The honest limit:** 72 more postings v1 lists as live are missing from day 2's lists but were **not** checked at their own URL (Ashby has no per-posting check; Greenhouse/Lever hit the 10-request cap). v2 records them as `absent_from_list`, not `gone`: memory says only what was observed.

Lever `01b41b49-7d43-4933-9ba7-06ebe0a2a749`, the case found before the plan, is one of these: unchecked by the run (cap), so v2 says `absent_from_list`. The 404 that showed it gone came from my pre-plan probe, which is not part of the run's evidence, so memory does not use it.
