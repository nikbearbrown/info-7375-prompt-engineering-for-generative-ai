# JS4 run 2026-12-06T230929Z: summary

Written by S10 (`js4/summary.py`). **Every number is in a table below**, and S11 (`js4/summary_check.py`, separate code) recomputes each one from the raw bodies, the trace, `checks.json`, the notes, the memory history and the saved Claude replies.

- **Day 1:** historical: JS2 live run 2026-11-10T215306Z, replayed from the saved bodies in `data/day1/`. Never fetched again.
- **Day 2:** live: JS4 run 2026-12-06T230929Z, one fetch at 2026-12-06T23:09:29+00:00 through JS2's loop (copied), exit `incomplete`.
- **Candidate:** the fictional persona Aarav Patel.

## Numbers

| Key | What | Value |
|---|---|---:|
| day1.ashby/linear | Day 1 unique ids (historical) | 33 |
| day1.greenhouse/anthropic | Day 1 unique ids (historical) | 677 |
| day1.lever/palantir | Day 1 unique ids (historical) | 304 |
| day2.ashby/linear | Day 2 unique ids (live) | 30 |
| day2.greenhouse/anthropic | Day 2 unique ids (live) | 666 |
| day2.lever/palantir | Day 2 unique ids (live) | 302 |
| new.ashby/linear | new on Day 2 | 1 |
| gone.ashby/linear | in the Day 1 list, not in the Day 2 list | 4 |
| still.ashby/linear | in both lists | 29 |
| new.greenhouse/anthropic | new on Day 2 | 209 |
| gone.greenhouse/anthropic | in the Day 1 list, not in the Day 2 list | 163 |
| still.greenhouse/anthropic | in both lists | 514 |
| new.lever/palantir | new on Day 2 | 22 |
| gone.lever/palantir | in the Day 1 list, not in the Day 2 list | 24 |
| still.lever/palantir | in both lists | 280 |
| diff.excluded | boards excluded from the diff, each with its reason | 1 |
| memory.final_version | memory version after S5 | 2 |
| memory.seen.ashby/linear | ids the memory has ever seen | 34 |
| memory.seen.greenhouse/anthropic | ids the memory has ever seen | 829 |
| memory.seen.lever/palantir | ids the memory has ever seen | 326 |
| shortlist.jobs | jobs on the shortlist (filter v1.1, one per group) | 45 |
| shortlist.postings | posting ids behind them | 57 |
| claims.total | claims checked (not counting planted ones) | 225 |
| claims.supported | claims supported | 225 |
| claims.not_supported | claims not supported | 0 |
| claims.cannot_tell | claims cannot tell | 0 |
| claims.unresolvable | claims unresolvable | 0 |
| claims.live.supported | live claims supported | 45 |
| claims.live.not_supported | live claims not supported | 0 |
| claims.live.cannot_tell | live claims cannot tell | 0 |
| claims.new.supported | new claims supported | 45 |
| claims.new.not_supported | new claims not supported | 0 |
| claims.new.cannot_tell | new claims cannot tell | 0 |
| claims.location.supported | location claims supported | 45 |
| claims.location.not_supported | location claims not supported | 0 |
| claims.location.cannot_tell | location claims cannot tell | 0 |
| claims.sponsorship.supported | sponsorship claims supported | 45 |
| claims.sponsorship.not_supported | sponsorship claims not supported | 0 |
| claims.sponsorship.cannot_tell | sponsorship claims cannot tell | 0 |
| claims.pay.supported | pay claims supported | 45 |
| claims.pay.not_supported | pay claims not supported | 0 |
| claims.pay.cannot_tell | pay claims cannot tell | 0 |
| pay.stated | shortlisted jobs whose text states a dollar amount | 45 |
| sponsorship.stated | shortlisted jobs whose text mentions visas, sponsorship, authorization, clearance or citizenship | 36 |
| notes.worker_a | Worker A notes | 45 |
| notes.worker_b.accepted | Worker B replies accepted by the validator | 45 |
| notes.worker_b.rejected | Worker B replies rejected or failed | 0 |
| notes.worker_b.not_run | Worker B jobs not run | 0 |
| notes.worker_b.match | Worker B MATCH opinions | 22 |
| notes.worker_b.not_match | Worker B NOT_MATCH opinions | 23 |
| notes.final_version | notes version after S8 and S9 | 90 |
| claude.calls | claude -p calls made in S9 | 45 |
| claude.cost_usd | their cost in US dollars, as each reply reports it | 1.88 |
| claude.seconds | seconds on the S9 clock | 75.6 |
| budget.claude_calls_limit | Claude call limit (P5) | 60 |
| budget.claude_seconds_limit | Claude time limit in seconds (P5) | 900 |
| budget.http_requests_used | HTTP requests used by S2 | 4 |
| budget.http_requests_limit | HTTP request limit (P1) | 8 |

## Boards excluded from the diff

| Board | Reason |
|---|---|
| greenhouse/js2-deliberately-missing-board | Day 1: no usable saved response (JS2's Day 1 data has only the three real boards); Day 2: failed (not_found), HTTP 404 |

## Remembered live, now gone

The memory says these postings were live on Day 1. They are not in the Day 2 list. The memory keeps them as seen, and their board's live set is now the Day 2 list. Up to five per board:

| Board | Id | Day 1 title |
|---|---|---|
| ashby/linear | 493579ff-3198-420f-ab6a-b8bb971cb513 | Senior / Staff Security Engineer |
| ashby/linear | 7ee0355b-85dd-4019-8e7f-8f3f38dc17cb | Account Executive, Growth (EMEA) |
| ashby/linear | c21af93e-210f-4969-8eaa-90fb16a5b720 | Account Executive, Startups |
| ashby/linear | f272fc4a-91a7-4dcf-9cb5-3600ebaf14e1 | Analytics Engineer |
| greenhouse/anthropic | 4595463008 | Security Software Engineer, Detection & Response Platform |
| greenhouse/anthropic | 4720576008 | TPU Performance Engineer |
| greenhouse/anthropic | 4741104008 | Engineering Manager, GPU (ML Accelerator) |
| greenhouse/anthropic | 4989155008 | Director, Technical Accounting - M&A |
| greenhouse/anthropic | 4991194008 | Senior Business Systems Analyst, Finance Systems |
| lever/palantir | 12d13a31-5764-4678-8835-809f0deae49b | Industrial Security Specialist |
| lever/palantir | 1a581b97-ce5b-4b4c-84b0-dd54cf8cfe14 | Corporate Counsel |
| lever/palantir | 1ef0cb77-03a2-4b60-b61d-ace924ef06e7 | Corporate Counsel |
| lever/palantir | 20f220d8-02bb-404f-bbf1-1022ff3df6b7 | International Accountant |
| lever/palantir | 2aa14e4f-d406-486e-9aa8-6ff3358d70a0 | Forward Deployed Software Engineer, New Grad - Commercial |

## Fresh is not true

A posting in today's list is **in the list**, which is all the live claim says. A list can still show a job that is closed, and a job can be open on a page the list leaves out. The Day 1 facts in the memory are **historical**: they say what the list showed on Day 1, and nothing about today. A board that fails on Day 2 keeps its Day 1 live set, labeled with its Day 1 source and date, never as live today.

## The shortlist: two workers, one notes file

Worker A is my rule filter (FILTER.md v1.1). Worker B is Claude's judgment, an opinion. The validator checks only its format. The last column counts this job's claim verdicts as supported / not supported / cannot tell.

| Job | Title | Worker A | Worker B | Claims |
|---|---|---|---|---|
| lever/palantir/ab7e3425-81d5-4705-a7b5-cd60c8a45cdb | Backend Software Engineer - Application Development | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/1345438c-ebfc-4fa5-b545-30c1414f317c | Backend Software Engineer - Defense | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/6fe5515f-f677-4d98-8ac2-1775a425f5e7 | Backend Software Engineer - Infrastructure | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/fb2d3222-dbd8-4e03-8d39-47b820e9509c | Backend Software Engineer - Infrastructure, Foundations | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/51ea4a3b-7764-4c87-96e4-310e19c856d5 | DevOps Engineer | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/c3f40e41-6258-4233-a7f9-091bf67df30b | DevOps Engineer | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/8aba5995-653d-4805-96e8-24488e6abf37 | Forward Deployed Software Engineer - Japan Forward Deployed | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/a39bf84c-6648-4871-bd07-9b882d401c4c | Forward Deployed Software Engineer - Korea Forward Deployed | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/3d0d9d92-0321-4459-a17d-fa1a76636a43 | Forward Deployed Software Engineer - Tactical Edge | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/29630180-0f10-4826-801f-12e226d3c7f1 | Forward Deployed Software Engineer - US Government | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/84131e3f-455e-47fc-9c11-898d95f09048 | Forward Deployed Software Engineer - US Government | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/ce8ca664-60dc-4f9a-8986-3c96673bcfdf | Forward Deployed Software Engineer - US Government | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/d83fac1c-353e-4b77-a586-3276b1090b6e | Forward Deployed Software Engineer - US Government | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/e82b696e-a085-4bbf-8bcb-6d2c4f8cf2f7 | Forward Deployed Software Engineer - US Government | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/be4ab5cb-9caa-4c2a-97b9-c73805fca4fc | Forward Deployed Software Engineer - US Government - Federal Health and Civilian | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/721fe5ca-73b8-4223-826e-93a528194821 | Platform Engineer - Identity Infrastructure | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/15844944-fb69-4b57-9531-e988650b20c6 | Software Engineer, New Grad - Production Infrastructure | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/1b690123-1766-4e75-a0ef-0f58afa864b4 | Data Engineer - Talent Acquisition Operations | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/7ea66860-ae93-4139-9388-b7284cb33f37 | Forward Deployed Software Engineer | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/dab396d4-2f14-4796-aac0-0d82883dccf0 | Forward Deployed Software Engineer | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/491a0133-b580-45c3-9fd4-2314faf82fb9 | Forward Deployed Software Engineer - Germany Forward Deployed | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/34b3a697-6e22-4751-befd-0b7921abbd5f | Forward Deployed Software Engineer - Intel | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/289ad049-7b4e-41e3-8a39-146fbeb6fb64 | Forward Deployed Software Engineer - US Government | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/5b0f37e6-8569-4a62-9e38-c5a4edc67dcf | Forward Deployed Software Engineer - US Government | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/a2e9ab0f-4dd1-4744-92b9-edc7ae393c58 | Forward Deployed Software Engineer - US Government | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/13f99633-43b5-4459-8e84-25073f257c18 | Forward Deployed Software Engineer - Warp Speed | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/fbca0358-083a-4222-bdbb-3bd729b48382 | Forward Deployed Software Engineer, New Grad - Intel, US Government | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/cbe90327-3e6e-451c-a54c-1d3cbcef5aeb | Forward Deployed Software Engineer, New Grad - US Government | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/d1ac83d0-e923-42a5-8e6d-58dd0cab25ca | Forward Deployed Software Engineer, New Grad - US Government | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/8f308f3e-43d2-49c9-accd-cc7af0f1565c | Software Engineer - Apollo Platform | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/afea07a8-2721-45e6-a9ca-6580f3f9783c | Software Engineer - Apollo Platform | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/6b4b087c-4fc6-476d-9e72-e1bc6ac6c62a | Software Engineer - Applied AI, Defense Applications | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/3c84af24-b7aa-483e-b2c3-e1d83494fe15 | Software Engineer - Developer Productivity | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/71ed917e-850a-484b-9454-fa66bdf24540 | Software Engineer - Frontend Developer Productivity | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/94984771-0704-446c-88c6-91ce748f6d92 | Software Engineer, New Grad | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/c34b424e-caf2-455a-b104-ae1096ccca29 | Software Engineer, New Grad | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/0a838e66-1ab0-4fc4-b4d3-4671c0352278 | Software Engineer, New Grad - Defense | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/4abf26b4-795c-420a-bf22-1ab98db268b4 | Software Engineer, New Grad - Infrastructure | keep | MATCH | 5 / 0 / 0 |
| lever/palantir/0fccbe95-2520-4df3-8600-7897656c06a2 | Forward Deployed Infrastructure Engineer - US Government | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/74748e0e-a0bc-4c53-a636-ef14e36d9b5e | Forward Deployed Infrastructure Engineer - US Government | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/27bf5707-96fa-460e-8a5b-53bc192ca87b | Forward Deployed Software Engineer  - Edge Autonomous Systems | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/cd2423c6-da68-430c-8be5-0ae7eea36497 | Software Engineer - Environment Platform | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/d5d83a8f-cb96-41cc-9612-c7224fbb2fbc | Software Engineer - Environment Platform | keep | NOT_MATCH | 5 / 0 / 0 |
| lever/palantir/90329118-d9b7-4b96-acdf-13377e3196ac | Software Engineer, New Grad - Query Engines | keep | NOT_MATCH | 5 / 0 / 0 |
| greenhouse/anthropic/5440427008 | Software Engineer, Sandboxing | keep | NOT_MATCH | 5 / 0 / 0 |

## Planted errors

- **X7b, fixture case (constructed posting):** not supported.
- **X7b, real-data case:** not supported.
- **X7 (this summary, planted copy):** checked by S11 after this file is written; see `summary-planted-check.json`.

## What this run did not check

- Whether any shortlisted job is still open on the employer's own page (P2: list membership only).
- Whether Claude's opinions are right. The validator checks format only.
- Anything about the employers beyond their own board data: no check here is independent of the employer.
