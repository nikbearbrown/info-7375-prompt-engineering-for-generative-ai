# JS4 day-run 2026-11-30T00-51-50Z (live)

Memory v0001 → v0003. Steps in order: watchers {'gh': ['W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7'], 'ashby': ['W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7']}, orchestrator ['O1', 'O2', 'O3', 'O5', 'O4']; a topological order of PLAN.md: {'gh': True, 'ashby': True}.

## Metrics (from the trace; recounted from the memory files)

| metric | value |
|---|---:|
| fetched_total | 1124 |
| boards_complete | 4 |
| boards_incomplete | 0 |
| new | 200 |
| relisted | 0 |
| still_listed | 924 |
| missing | 193 |
| gone_confirmed | 15 |
| kept_new | 6 |
| checks_failed | 28 |
| stale_writes_rejected | 1 |
| memory_version | 3 |

Independent recount from memory files: {'new': 200, 'relisted': 0, 'still_listed': 924, 'missing': 193, 'gone_confirmed': 15, 'kept_new': 6}; mismatch: none.

## Watchers

- **gh**: {'watcher': 'gh', 'base_version': 1, 'result': 'accepted', 'version': 3, 'sha256': '505a0b3568c27d7fdaac3bb24726ae9bc635a537f8a18a3731a3982070e308ee', 'stale_writes_rejected': 1}; budget {'requests': 17, 'per_job_checks': 15, 'stopped': ['max_per_job_checks'], 'unchecked_missing': 170}
  - greenhouse/stripe: status 200, 771 postings, complete=True 
  - greenhouse/figma: status 200, 140 postings, complete=True 
- **ashby**: {'watcher': 'ashby', 'base_version': 1, 'result': 'accepted', 'version': 2, 'sha256': '625ce8b95f4266eb0fc62343c9e6ec0d341c2eacc94e09b7c7745c5ab3a9bd8e', 'stale_writes_rejected': 0}; budget {'requests': 2, 'per_job_checks': 0, 'stopped': [], 'unchecked_missing': 0}
  - ashby/ramp: status 200, 183 postings, complete=True 
  - ashby/linear: status 200, 30 postings, complete=True 

## Claim checks (result counts)

| check (claim) | pass | fail | cannot_check |
|---|---:|---:|---:|
| K1 (L1) | 0 | 0 | 45 |
| K2 (N1) | 6 | 0 | 0 |
| K2 (all new postings) | 177 | 23 | 0 |
| K3 (R1) | 0 | 14 | 31 |
| K4 (C1) | 45 | 0 | 0 |
| K4 (C2) | 148 | 0 | 0 |
| K4 (C3) | 45 | 0 | 0 |
| K4 (C4) | 35 | 0 | 10 |
| K4 (C5) | 0 | 0 | 45 |
| K5 (P1) | 8 | 14 | 23 |

## Claude summary (O2) and its check (O3)

Verdict: **accepted**.

- `fetched_total` = 1124: The watcher fetched 1124 postings in total.
- `boards_complete` = 4: 4 boards were fetched completely.
- `boards_incomplete` = 0: 0 boards were incomplete.
- `new` = 200: 200 postings were new.
- `kept_new` = 6: The filter kept 6 new postings.
- `still_listed` = 924: 924 postings are still listed.
- `missing` = 193: 193 postings were missing from listings.
- `gone_confirmed` = 15: 15 missing postings were confirmed gone.
- `checks_failed` = 28: 28 checks failed.
- `stale_writes_rejected` = 1: 1 stale write was rejected.
- `memory_version` = 3: The shared memory is at version 3.

- pass: fetched_total: 1124 = trace
- pass: boards_complete: 4 = trace
- pass: boards_incomplete: 0 = trace
- pass: new: 200 = trace
- pass: kept_new: 6 = trace
- pass: still_listed: 924 = trace
- pass: missing: 193 = trace
- pass: gone_confirmed: 15 = trace
- pass: checks_failed: 28 = trace
- pass: stale_writes_rejected: 1 = trace
- pass: memory_version: 3 = trace


## Day diff (O5)

- ashby/linear: now_missing 3
- ashby/ramp: new 27, now_missing 20
- greenhouse/figma: new 19, now_missing 23
- greenhouse/stripe: new 154, now_gone 15, now_missing 147

## Fresh is not true: 208 postings memory listed as live, found missing or gone

- `ashby/linear/493579ff-3198-420f-ab6a-b8bb971cb513` 'Senior / Staff Security Engineer': memory said listed as of 2026-11-11T01:26:36.657111+00:00 (seed:60f80a8bce006d75); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/linear?includeCompensation=true status 200)
- `ashby/linear/c21af93e-210f-4969-8eaa-90fb16a5b720` 'Account Executive, Startups': memory said listed as of 2026-11-11T01:26:36.657111+00:00 (seed:60f80a8bce006d75); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/linear?includeCompensation=true status 200)
- `ashby/linear/f272fc4a-91a7-4dcf-9cb5-3600ebaf14e1` 'Analytics Engineer': memory said listed as of 2026-11-11T01:26:36.657111+00:00 (seed:60f80a8bce006d75); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/linear?includeCompensation=true status 200)
- `ashby/ramp/13fe8467-b624-4f30-8aad-af441dfb1797` 'Technical Consultant, Strategic, Oracle Cloud': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `ashby/ramp/198150d6-789a-4ef8-999f-93a49656d4f1` 'Software Engineer, Engineering Platform': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `ashby/ramp/397d2098-59c4-4987-9ca9-ec019c37000e` 'Senior Credit Underwriter | UK': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `ashby/ramp/465799ed-c58b-4c6a-a290-2e95b52ef0bb` 'Tech Lead and Manager (TLM), Production Engineering': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `ashby/ramp/4e6fffef-bb23-4623-ad86-95b840dd51be` 'Director, Partnerships': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `ashby/ramp/530d1596-c1bf-41aa-9915-548a692ed66e` 'Manager, Sales Development, Public Sector': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `ashby/ramp/566c4ad0-03ea-4022-8f11-04f0d8969f97` 'Growth Creative Designer, International': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `ashby/ramp/5cc4e600-1b28-4083-8a70-90f790112f89` 'Senior Associate, Strategic Finance': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `ashby/ramp/606475af-b74f-42c4-978a-dde138a86ac7` 'Associate, Strategic Finance': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `ashby/ramp/6075e1dc-c833-4e27-a789-61d3a596c66c` 'Senior Security Engineer, Identity': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `ashby/ramp/883fbb33-65a9-4ace-97ad-2a1f588020c2` 'AI Account Executive, Glass': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)
- `ashby/ramp/a0a26a90-7c9a-4a45-a042-ae646911930a` 'Customer Activation Manager | AI Spend': memory said listed as of 2026-11-11T01:26:36.205923+00:00 (seed:8ec166ca1b3bd791); now **missing** (live_fetch  https://api.ashbyhq.com/posting-api/job-board/ramp?includeCompensation=true status 200)

M5: 208 of these had an `as_of` older than 24 hours.

