# JS4 day-run 2026-11-30T21-33-15Z (live)

Memory v0003 → v0005. Steps in order: watchers {'gh': ['W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7'], 'ashby': ['W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7']}, orchestrator ['O1', 'O2', 'O3', 'O5', 'O4']; a topological order of PLAN.md: {'gh': True, 'ashby': True}.

## Metrics (from the trace; recounted from the memory files)

| metric | value |
|---|---:|
| fetched_total | 1112 |
| boards_complete | 4 |
| boards_incomplete | 0 |
| new | 9 |
| relisted | 2 |
| still_listed | 1101 |
| missing | 176 |
| gone_confirmed | 38 |
| kept_new | 0 |
| checks_failed | 26 |
| stale_writes_rejected | 1 |
| memory_version | 5 |

Independent recount from memory files: {'new': 9, 'relisted': 2, 'still_listed': 1101, 'missing': 176, 'gone_confirmed': 38, 'kept_new': 0}; mismatch: none.

## Watchers

- **gh**: {'watcher': 'gh', 'base_version': 3, 'result': 'accepted', 'version': 5, 'sha256': '959c57e0f0e78a9014580049486e33595fbfaa0a95c0e9c2da88121443ed2c0b', 'stale_writes_rejected': 1}; budget {'requests': 17, 'per_job_checks': 15, 'stopped': ['max_per_job_checks'], 'unchecked_missing': 175}
  - greenhouse/stripe: status 200, 766 postings, complete=True 
  - greenhouse/figma: status 200, 134 postings, complete=True 
- **ashby**: {'watcher': 'ashby', 'base_version': 3, 'result': 'accepted', 'version': 4, 'sha256': 'eb78cc1c937a58ae86a247b90a4f62a8678de31ce0ff39f843313ee72f226520', 'stale_writes_rejected': 0}; budget {'requests': 2, 'per_job_checks': 0, 'stopped': [], 'unchecked_missing': 0}
  - ashby/ramp: status 200, 182 postings, complete=True 
  - ashby/linear: status 200, 30 postings, complete=True 

## Claim checks (result counts)

| check (claim) | pass | fail | cannot_check |
|---|---:|---:|---:|
| K1 (L1) | 0 | 0 | 45 |
| K2 (all new postings) | 7 | 2 | 0 |
| K3 (R1) | 0 | 13 | 32 |
| K4 (C1) | 45 | 0 | 0 |
| K4 (C2) | 151 | 0 | 0 |
| K4 (C3) | 45 | 0 | 0 |
| K4 (C4) | 35 | 0 | 10 |
| K4 (C5) | 0 | 0 | 45 |
| K5 (P1) | 8 | 13 | 24 |

## Claude summary (O2) and its check (O3)

Verdict: **accepted**.

- `fetched_total` = 1112: 1112 postings were fetched in total.
- `boards_complete` = 4: 4 boards were fetched completely.
- `new` = 9: 9 postings are new.
- `relisted` = 2: 2 postings were relisted.
- `missing` = 176: 176 postings are missing from the lists.
- `gone_confirmed` = 38: 38 missing postings were confirmed gone.
- `kept_new` = 0: 0 new postings were kept by the filter.
- `checks_failed` = 26: 26 per-job checks failed.
- `stale_writes_rejected` = 1: 1 stale write was rejected.
- `memory_version` = 5: Memory is now at version 5.

- pass: fetched_total: 1112 = trace
- pass: boards_complete: 4 = trace
- pass: new: 9 = trace
- pass: relisted: 2 = trace
- pass: missing: 176 = trace
- pass: gone_confirmed: 38 = trace
- pass: kept_new: 0 = trace
- pass: checks_failed: 26 = trace
- pass: stale_writes_rejected: 1 = trace
- pass: memory_version: 5 = trace


## Day diff (O5)

- ashby/linear: now_gone 3
- ashby/ramp: now_gone 20, now_missing 1
- greenhouse/figma: now_missing 6
- greenhouse/stripe: new 9, now_gone 15, now_missing 16, relisted 2

## Fresh is not true: 23 postings memory listed as live, found missing or gone

- `ashby/ramp/42527ca9-03b9-499e-a5c4-18e4245af138` 'Software Engineer, Backend, Developer API': memory said listed as of 2026-11-30T00:51:51+00:00 (ashby:18cd1012a8c33c5b); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `greenhouse/figma/5620034004` 'Manager, Strategic Sales': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:ac34b5db4197985f); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/figma/5988684004` 'Senior Account Executive, UK Government (London, United Kingdom)': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:ac34b5db4197985f); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/figma/5989185004` 'Product Manager, AI Growth': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:ac34b5db4197985f); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/figma/5993635004` 'Solutions Consultant (Sydney, Australia)': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:ac34b5db4197985f); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/figma/6150074004` 'Executive Communications Manager': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:ac34b5db4197985f); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/figma/6253961004` 'Technical Quality Specialist - Figma Weave (Tokyo, Japan)': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:ac34b5db4197985f); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/stripe/8023524` 'Technical Account Manager': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:13fb9e5ce28cf115); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/stripe/8069506` 'Engineering Manager, Machine Learning - Fraud Detection': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:13fb9e5ce28cf115); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/stripe/8090126` 'Partner Development Manager, Link - Payments Partnerships': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:13fb9e5ce28cf115); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/stripe/8142856` 'Technical Recruiter (Fixed Term Contract)': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:13fb9e5ce28cf115); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/stripe/8197886` 'Machine Learning Engineer, Link': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:13fb9e5ce28cf115); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/stripe/8204649` 'Head of Product Sales, Payouts': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:13fb9e5ce28cf115); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/stripe/8208521` 'Customer Success Manager, Enterprise': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:13fb9e5ce28cf115); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true&pay_transparency=true status 200)
- `greenhouse/stripe/8209633` 'Program Manager, Deal Operations': memory said listed as of 2026-11-30T00:51:51+00:00 (gh:13fb9e5ce28cf115); now **missing** (live_fetch  https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true&pay_transparency=true status 200)

M5: 0 of these had an `as_of` older than 24 hours.

