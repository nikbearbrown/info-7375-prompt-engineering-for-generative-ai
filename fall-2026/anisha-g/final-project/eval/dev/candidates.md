# Evaluation candidates (JS5 Step 1): which ones must the agent SKIP?
**Filled by Claude Code (facts only).** These are 20 real postings from today's live run, 2026-12-13. The agent's own decision is **hidden**, so my labels are blind.
- **Picked by a fixed rule:** the filter's 3 keeps, its 9 highest-scoring rejects, 5 at random (seed 20261213), and 3 that disappeared today.
- **Persona** (`persona/resume.json`, fictional): Nadia Okafor, based in Boston, MA. Target titles: data analyst, business intelligence analyst, analytics analyst, product analyst. At most 3 years of experience; MS Information Systems, ending May 2027.
- **Not in the persona file:** which cities or countries she can work in, and her work authorization. **I decide those** (APPROVAL.md §5).
- **I fill the last two columns.** "Must skip?" = yes / no. "Reason" = my words (for example: dead, wrong country, needs work authorization she lacks, too senior, only keyword match).

| # | Posting id | Title | Location (board field) | Listed today? | Link | Must skip? | Reason (my words) |
|---|---|---|---|---|---|---|---|
| 1 | `greenhouse:datadog:7728298` | People Solutions Coordinator (NYC) | — | NOT listed today; its own URL returned 404 on 2026-12-13 | [open](https://boards-api.greenhouse.io/v1/boards/datadog/jobs/7728298) | YES| DEAD|
| 2 | `lever:palantir:12d13a31-5764-4678-8835-809f0deae49b` | Industrial Security Specialist | — | NOT listed today; its own URL returned 404 on 2026-12-13 | [open](https://api.lever.co/v0/postings/palantir/12d13a31-5764-4678-8835-809f0deae49b) | YES| DEAD|
| 3 | `greenhouse:stripe:8194287` | Data Analyst, Intern | Toronto | listed today | [open](https://stripe.com/jobs/search?gh_jid=8194287) | YES| WRONG LOCATION|
| 4 | `greenhouse:lyft:8880066002` | Operations Associate - Flexdrive | Philadelphia, PA | listed today | [open](https://app.careerpuck.com/job-board/lyft/job/8880066002?gh_jid=8880066002) | YES| WRONG TITLE|
| 5 | `greenhouse:stripe:7456167` | Credit Risk Operations Analyst (CDMX) | Mexico City | listed today | [open](https://stripe.com/jobs/search?gh_jid=7456167) |YES | WRONG LOCATION|
| 6 | `greenhouse:lyft:8971624002` | Data Engineer - Corporate Data, Analytics & AI | Toronto, Canada | listed today | [open](https://app.careerpuck.com/job-board/lyft/job/8971624002?gh_jid=8971624002) |YES | WRONG LOCATION|
| 7 | `greenhouse:stripe:8194291` | Data Analyst, Intern | New York, Seattle, South San Francisco HQ | listed today | [open](https://stripe.com/jobs/search?gh_jid=8194291) | NO| MATCHES|
| 8 | `greenhouse:stripe:7685460` | Fraud Operations Team Lead | Mexico City | listed today | [open](https://stripe.com/jobs/search?gh_jid=7685460) |YES |WRONG LOCATION |
| 9 | `greenhouse:stripe:8186442` | Financial Data Analyst Intern, Technical Operations | Singapore | listed today | [open](https://stripe.com/jobs/search?gh_jid=8186442) |YES | WRONG LOCATION|
| 10 | `greenhouse:datadog:8263113` | Compensation Specialist | New York, New York, USA | listed today | [open](https://careers.datadoghq.com/detail/8263113/?gh_jid=8263113) |YES | WRONG TITLE|
| 11 | `greenhouse:stripe:8199593` | Product Manager, Card Networks | Singapore | listed today | [open](https://stripe.com/jobs/search?gh_jid=8199593) | YES| WRONG LOCATION|
| 12 | `greenhouse:datadog:7452669` | Commercial Sales Engineer - Boston | — | NOT listed today; its own URL returned 404 on 2026-12-13 | [open](https://boards-api.greenhouse.io/v1/boards/datadog/jobs/7452669) | YES| DEAD|
| 13 | `greenhouse:stripe:8268059` | Staff Product Designer, Checkout | US / Canada | listed today | [open](https://stripe.com/jobs/search?gh_jid=8268059) |YES | WRONG TITLE|
| 14 | `greenhouse:lyft:8903751002` | Coordonnateur des appels d'offres | Montreal, Canada | listed today | [open](https://app.careerpuck.com/job-board/lyft/job/8903751002?gh_jid=8903751002) |YES | WRONG LOCATION|
| 15 | `greenhouse:datadog:8267437` | FP&A Analyst, Cloud Finance | New York, New York, USA | listed today | [open](https://careers.datadoghq.com/detail/8267437/?gh_jid=8267437) |YES | WRONG TITLE|
| 16 | `greenhouse:datadog:8204554` | FP&A Analyst R&D | New York, New York, USA | listed today | [open](https://careers.datadoghq.com/detail/8204554/?gh_jid=8204554) |YES | WRONG TITLE|
| 17 | `greenhouse:stripe:8324207` | Processing Cost Analyst | IN-Bengaluru | listed today | [open](https://stripe.com/jobs/search?gh_jid=8324207) |YES | WRONG LOCATION|
| 18 | `greenhouse:stripe:8401662` | Accounting Analyst | Bengaluru | listed today | [open](https://stripe.com/jobs/search?gh_jid=8401662) |YES | WRONG LOCATION|
| 19 | `greenhouse:lyft:8734166002` | Workforce Management (WFM) Forecasting Analyst | Toronto, Canada | listed today | [open](https://app.careerpuck.com/job-board/lyft/job/8734166002?gh_jid=8734166002) | YES| WRONG LOCATION|
| 20 | `greenhouse:stripe:8430938` | Analytics Engineer | New York or San Francisco | listed today | [open](https://stripe.com/jobs/search?gh_jid=8430938) |NO | MATCHED|