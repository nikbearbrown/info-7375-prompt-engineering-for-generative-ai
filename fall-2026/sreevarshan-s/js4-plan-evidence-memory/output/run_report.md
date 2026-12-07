# Run report — run_1

- **Run label:** run_1
- **Date:** 2026-11-30 (liveness run started 2026-11-30T16:59:42+00:00)
- **Total postings:** 47
- **Live:** 35
- **Gone:** 12

## Top 5 by score

| # | Board | Title | Score |
|---|---|---|---|
| 1 | spotify | Backend Engineer - Data Platform | 100 |
| 2 | spotify | Backend Engineer - Data Platform | 100 |
| 3 | spotify | Data Scientist  - Business Analytics | 100 |
| 4 | spotify | Machine Learning Engineer - Subscriptions | 100 |
| 5 | spotify | Senior Data Engineer - Data Platform | 100 |

Score distribution: {'60': 26, '100': 9}. 9 postings share the cut-off score, so this top 5 is a tie-break (notes order (filter_results.json order: databricks, stripe, spotify, then file order)), not a ranking.

## Seniority flags

18 of 35 live postings have no seniority word and are flagged entry_level_candidate:

- databricks: Specialist Solutions Architect - Data Engineering
- databricks: Specialist Solutions Architect - Data Engineering & Warehousing (Financial Services) 
- databricks: Sr. Developer Advocate, AI and Machine Learning
- databricks: Sr. Specialist Solutions Architect -AI&ML Engineer
- stripe: Data Scientist
- stripe: Data Scientist
- stripe: Machine Learning Engineer, Growth Platform
- stripe: Machine Learning Engineer, Radar
- stripe: Master's Machine Learning Engineer, Intern
- stripe: Master's Machine Learning Engineer, Intern
- stripe: PhD Data Scientist, Intern
- stripe: PhD Data Scientist, Intern
- stripe: PhD Machine Learning Engineer, Intern
- stripe: PhD Machine Learning Engineer, Intern
- spotify: Backend Engineer - Data Platform
- spotify: Backend Engineer - Data Platform
- spotify: Data Scientist  - Business Analytics
- spotify: Machine Learning Engineer - Subscriptions

## Verification (from verification_report.md)

| Summary checked | Claim | Result | Check type |
|---|---|---|---|
| summary.json | live_count matches live entries in liveness_results.json | pass | cross_check |
| summary.json | every top_5_by_score posting is live in liveness_results.json (same board, id, title) | pass | cross_check |
| summary.json | gone_count matches gone entries in liveness_results.json | pass | cross_check |
| summary.json | trace.jsonl records the actions, including write_summary for this run_label | pass | trace_check |
| summary.json | live_count matches live_postings recorded in trace.jsonl | pass | trace_check |
| summary_with_error.json | live_count matches live entries in liveness_results.json | fail | cross_check |
| summary_with_error.json | every top_5_by_score posting is live in liveness_results.json (same board, id, title) | pass | cross_check |
| summary_with_error.json | gone_count matches gone entries in liveness_results.json | pass | cross_check |
| summary_with_error.json | trace.jsonl records the actions, including write_summary for this run_label | pass | trace_check |
| summary_with_error.json | live_count matches live_postings recorded in trace.jsonl | fail | trace_check |

Planted error (live_count + 10 in summary_with_error.json): **caught**.

## Fresh is not true

**Senior Software Engineer (Data Platform)** (databricks, id 7647369002)

This posting was in the JS3 shortlist as live on 2026-11-06. It returned 404 on 2026-11-30. Memory source: liveness_results.json run_1.

Detail: "live on 2026-11-06" means it was listed on the databricks board when JS2 fetched it at 2026-11-06T19:10:45Z; JS3 itself made no liveness check. The 404 was at 2026-11-30T16:59:43+00:00 from https://boards-api.greenhouse.io/v1/boards/databricks/jobs/7647369002, and the posting was also absent from the board's full job list (output/confirmation/confirm_gone_result.json).

Which state said it was live: JS2's saved fetch of the databricks board (20261106T191045895303Z-greenhouse-databricks.json, 2026-11-06T19:10:45Z) listed this posting, and JS3 carried it forward as a passed posting in filter_results.json and the shortlist packet. That 2026-11-06 snapshot is the stale "live" fact. JS4's own memory never listed it as live: version 1 (run_1) was written after the liveness check and already records it as gone.

## Memory

- **Version:** 1 (run_label run_1, written 2026-11-30T20:11:25+00:00)
- **Postings in memory:** 47

Provenance:

- `version`: memory.write_memory: 1 if no memory.json existed, else the version on disk + 1
- `written_at`: memory.write_memory: UTC clock at the time of this write
- `run_label`: caller argument to memory.write_memory
- `postings[].id`: liveness_results.json results[].id (from eng_job_3 filter_results.json via js4.load_postings)
- `postings[].board`: liveness_results.json results[].board (company / ATS board name)
- `postings[].title`: liveness_results.json results[].title (from eng_job_3 filter_results.json)
- `postings[].status`: liveness_results.json results[].status (js4.liveness HTTP check)
- `postings[].checked_at`: liveness_results.json results[].checked_at (time of the deciding HTTP attempt; null if never checked)
- `postings[].source`: memory.write_memory: source file, run_label, liveness run started_at, checked_at
