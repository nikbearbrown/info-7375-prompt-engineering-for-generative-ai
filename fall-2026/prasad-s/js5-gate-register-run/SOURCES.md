# SOURCES.md: JS4

**Author:** Prasad Shinde

## The course, and my own earlier work
- The JS4 brief, "The Plan, the Evidence, and the Memory" (INFO 7375, Fall 2026), as given in the course materials.
- The instructor's Lectern: reference only, no code copied (PLAN.md header).
- My own JS1–JS3 work in this repository (js1-contract-and-watch/, js2-loop-tools-diff/, js3-filter-tool-score/). JS4 started from JS3 at fbfebef8.
- My own Reallocation Engine Mode Build: the fake-id control pattern behind S5's liveness controls (the pattern only, no code; PLAN.md header, R3).

## Vendor documentation
- Greenhouse Job Board API: GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs/{job_id}, unauthenticated. https://developers.greenhouse.io/job-board.html, read 2026-11-27. The basis of CONTRACT.md v0.13 item 1, together with the probe (probes/2026-11-27/).
- Ashby's public Job Postings API, with one documented endpoint, GET https://api.ashbyhq.com/posting-api/job-board/{JOB_BOARD_NAME}. https://developers.ashbyhq.com/docs/public-job-posting-api, read 2026-11-27. The basis of Notion's list-only liveness (probes/2026-11-27/ashby.txt).
- Ashby's per-posting call, jobPosting.info, belongs to its authenticated API; an OpenAPI listing shows BasicAuth. https://apis.io/apis/ashby/ashby-job-posting-api/, read 2026-11-27. GATE.md §5 never lets the agent use a credential.
- A third-party write-up of Ashby's API that names the isListed field. https://dev.to/zsevic/integration-with-ashby-public-jobs-api-34n6, read 2026-11-27. It prompted the isListed count in the probe and the guard in CONTRACT.md v0.13 item 3; the count itself is mine.

## Law cited in EVIDENCE_MATRIX.md
- New York City Commission on Human Rights, "Salary Transparency in Job Advertisements": since November 1, 2022, employers advertising jobs in New York City must include a good-faith salary range. https://www.nyc.gov/site/cchr/media/pay-transparency.page and the fact sheet https://www.nyc.gov/assets/cchr/downloads/pdf/publications/Salary-Transparency-Factsheet.pdf, read 2026-11-29. EVIDENCE_MATRIX.md v1.1 §3 cites the rule as the reason stated pay was expected on New York roles. The claim was written on 2026-11-27 without a source; the source was found and read on 2026-11-29.

## AI assistance
- Claude Code (Anthropic, the desktop app) wrote the code and tests in builds 1–5 from my prompts. Its reports, and my answers to its questions, are recorded in CONTRACT.md v0.14–v0.18.
- Claude (Claude.ai, Anthropic) reviewed PLAN.md, EVIDENCE_MATRIX.md and PREMORTEM.md, and drafted text, scripts and commands at my request. Each document's changelog and each commit message says what it drafted. The decisions are mine.