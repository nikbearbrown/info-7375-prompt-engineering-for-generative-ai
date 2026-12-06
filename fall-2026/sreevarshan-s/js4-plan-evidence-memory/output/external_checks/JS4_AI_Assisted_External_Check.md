# JS4 — AI-assisted external posting cross-check

**Review date:** 2026-11-30
**Reviewer:** ChatGPT (AI-assisted review; not manually performed by the student)
**Source file:** user-provided `liveness_results.json` (original run `2026-11-30T16:59:42Z` to `16:59:55Z`)

## Sampling and method

- ChatGPT selected six exact posting records: one `live` and one `gone` from each of Databricks, Stripe, and Spotify. The Stripe and Spotify pairs deliberately use identical titles with different posting IDs.
- Looked up the exact `check_url` and `url` where available using a web retrieval service; inspected official company career and application pages where accessible.
- Important limitation: web retrieval may return cached copies, may block some ATS endpoints, and does not expose a contemporaneous raw HTTP response for every URL. Do **not** call these six fresh independent API validations.

## Per-posting observations

| Row | Employer / posting | Posting ID | Agent status (Nov 30) | External observation | Conclusion |
|---:|---|---|---|---|---|
| 1 | Databricks — Senior Applied ML Engineer - ML4Sys | `8656900002` | **live** (`200` saved) | Official careers page lists the exact ID and an Apply now control; indexed/crawled today. [Source](https://www.databricks.com/company/careers/engineering---pipeline/senior-applied-ml-engineer---ml4sys--8656900002?gh_jid=8656900002) | Corroborated on public careers page; independent ATS status not obtained. |
| 3 | Databricks — Senior Software Engineer (Data Platform) | `7647369002` | **gone** (`404` saved) | Official careers page and a Greenhouse JSON result are present in older cached snapshots (last week), despite the agent recording 404 on Nov 30. Cached historical pages do not establish status at the later check time. [Source](https://www.databricks.com/company/careers/engineering---pipeline/senior-software-engineer-data-platform-7647369002?gh_jid=7647369002) | Inconclusive; not a verified contradiction or confirmation. |
| 23 | Stripe — Machine Learning Engineer, Radar | `8243617` | **live** (`200` saved) | Official careers page indexed five days earlier and Greenhouse application page indexed yesterday; both show the exact ID and an application form. [Source](https://job-boards.greenhouse.io/embed/job_app?for=stripe&token=8243617) | Corroborated by recent official public pages, but contemporaneous ATS status not obtained. |
| 24 | Stripe — Machine Learning Engineer, Radar | `7983456` | **gone** (`404` saved) | Official careers and embedded Greenhouse application pages exist in older cached snapshots (last week / two weeks ago). They cannot establish availability after the agent’s Nov 30 observation. [Source](https://job-boards.greenhouse.io/embed/job_app?for=stripe&token=7983456) | Inconclusive; cached application is not proof the role remained active on Nov 30. |
| 45 | Spotify — Staff Machine Learning Engineer, Home Surfaces | `281e7db9-86ba-4a1c-8773-c23b96ed32dc` | **gone** (`404` saved) | Exact Spotify Lever careers URL returned HTTP 403 to the web retrieval service; exact Lever API inaccessible through this environment. A 403 from this tool is not a posting 404. [Source](https://jobs.lever.co/spotify/281e7db9-86ba-4a1c-8773-c23b96ed32dc) | Not independently verified: access blocked. |
| 46 | Spotify — Staff Machine Learning Engineer, Home Surfaces | `6af8894a-752f-4485-be70-a6685e5fd696` | **live** (`200` saved) | Exact Spotify Lever careers URL returned HTTP 403 to the web retrieval service; exact Lever API inaccessible through this environment. [Source](https://jobs.lever.co/spotify/6af8894a-752f-4485-be70-a6685e5fd696) | Not independently verified: access blocked. |

## Primary source links (exact posting IDs)

- **Row 1** — databricks, id `8656900002`: [original ATS check endpoint](https://boards-api.greenhouse.io/v1/boards/databricks/jobs/8656900002); [original public posting](https://databricks.com/company/careers/open-positions/job?gh_jid=8656900002)
- **Row 3** — databricks, id `7647369002`: [original ATS check endpoint](https://boards-api.greenhouse.io/v1/boards/databricks/jobs/7647369002); [original public posting](https://databricks.com/company/careers/open-positions/job?gh_jid=7647369002)
- **Row 23** — stripe, id `8243617`: [original ATS check endpoint](https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8243617); [original public posting](https://stripe.com/jobs/search?gh_jid=8243617)
- **Row 24** — stripe, id `7983456`: [original ATS check endpoint](https://boards-api.greenhouse.io/v1/boards/stripe/jobs/7983456); [original public posting](https://stripe.com/jobs/search?gh_jid=7983456)
- **Row 45** — spotify, id `281e7db9-86ba-4a1c-8773-c23b96ed32dc`: [original ATS check endpoint](https://api.lever.co/v0/postings/spotify/281e7db9-86ba-4a1c-8773-c23b96ed32dc); [original public posting](https://jobs.lever.co/spotify/281e7db9-86ba-4a1c-8773-c23b96ed32dc)
- **Row 46** — spotify, id `6af8894a-752f-4485-be70-a6685e5fd696`: [original ATS check endpoint](https://api.lever.co/v0/postings/spotify/6af8894a-752f-4485-be70-a6685e5fd696); [original public posting](https://jobs.lever.co/spotify/6af8894a-752f-4485-be70-a6685e5fd696)

## Bottom line

- **Agent run evidence:** The uploaded JSON states 47 requests, 35 `live`, 12 `gone`, no errors, no unchecked (at 16:59 UTC on Nov 30). These are results reported by the agent, not six fresh observations made here.
- **External review:** 1 current-day public-careers listing corroborated, 1 recent official listing/application corroborated, 2 `gone` records inconclusive because older cached pages remain, and 2 Spotify records inaccessible (HTTP 403 to this reviewer).
- **No proved conflict:** This review does not establish that any saved agent status was incorrect. Equally, it does **not** independently confirm all six exact ATS statuses.
- **Existing project evidence:** If `output/confirmation/confirm_gone_result.json` records three successful board-list checks, that is a separate Claude Code-run validation; it was not independently repeated in this review.

## Appropriate sign-off wording

"ChatGPT reviewed six exact-ID postings against accessible public career pages. It corroborated two public listings but could not independently establish the current ATS states for the other four because of cached pages and access restrictions. I examined the resulting AI-assisted report; I did not personally perform these six web checks."

**Do not** mark this as `verified by me independently`, `6/6 confirmed`, or `official ATS status rechecked in real time`.
