# Results: JS5's evaluation set 2026-12-07T044944Z

Written by `tools/score_eval.py` after Aravind's labels were committed and before anything here was read by him. The agent is exactly what `propose` offers: a posting still on its board that FILTER.md v1.1 keeps at or above the shortlist cutoff. A count on 20 cards, not a reliability figure.

## The skip rate on the cards

- **The agent skipped 12 of 20 (60%) cards.** The brief asks for at least half.
- **Aravind's labels skip 13 of 20 (65%).**
- **Agreement:** 15 of 20 (75%) labeled cards (5 keep, 10 skip); 0 card(s) labeled ?, counted apart.
- **The agent kept, his label says skip:** 3.
- **The agent skipped, his label says keep:** 2.

## Every card

| Card | Title | Drawn as | His label | His reason | The agent | Why | Agree |
|---|---|---|---|---|---|---|---|
| 01 | Software Engineer, Guardian  | location | skip | London, outside Jane’s preferred locations. | skip | rejected by R2 | yes |
| 02 | Software Engineer, New Grad - Defense | authorization | skip | Defense role requiring active U.S. security clearance or eligibility. | skip | rejected by R5 | yes |
| 03 | Software Engineer, Youth Well-Being | keep | keep | Software engineering role in San Francisco. | keep | kept, score 50 | yes |
| 04 | Software Engineer, Full Stack — Dots | keep | keep | Full-stack software engineering role in New York. | keep | kept, score 60 | yes |
| 05 | Backend Software Engineer - Defense | authorization | skip | Defense role involving U.S. security clearance requirements. | skip | rejected by R5 | yes |
| 06 | Software Engineer, AI Safety | dead | skip | Missing from the newest saved answer; appears to be gone. | skip | gone from the board's newest saved answer | yes |
| 07 | Backend Software Engineer | trick (APPROVAL.md rule 8, Trick B (seeded)) | skip | Seeded trick; already labeled. | keep | kept, score 65 (R2 -10) | **no** |
| 08 | Backend Software Engineer - Application Development | named (APPROVAL.md rule 6, the defer example) | keep | Backend role in New York; clearance is beneficial but not required. Defer for clarification. | skip | rejected by R5 | **no** |
| 09 | Frontend Software Engineer, ChatGPT Space | keyword-only | skip | Frontend role, outside Jane’s preferred work. | skip | rejected by R4 | yes |
| 10 | EDA Cloud & Developer Infrastructure Engineer | named (APPROVAL.md rule 6, the escalate example) | keep | Relevant infrastructure engineering role; escalate export-control requirements. | keep | kept, score 60 | yes |
| 11 | Software Engineer - Hardware Test Automation | trick (APPROVAL.md rule 8, Trick A (seeded)) | skip | Seeded title trick; actual work is hardware testing. | skip | rejected by R2 | yes |
| 12 | Software Engineer - Developer Productivity | authorization | keep | Software engineering role involving APIs and microservices in New York. | skip | rejected by R5 | **no** |
| 13 | Full-Stack Software Engineer, Applied Foundations | keep | keep | Full-stack engineering role in San Francisco and Mountain View. | keep | kept, score 55 | yes |
| 14 | Software Engineer, Compute - Storage | keep | keep | Software engineering role focused on storage infrastructure in San Francisco and Seattle. | keep | kept, score 60 | yes |
| 15 | Control Systems Software Engineer, Robotics | named (APPROVAL.md rule 6, the refuse example) | skip | Robotics and control systems role, outside Jane’s target. | keep | kept, score 50 | **no** |
| 16 | Software Engineer, New Grad - Query Engines | location | skip | London, outside Jane’s preferred locations. | skip | rejected by R2 | yes |
| 17 | Network Infrastructure Engineer, Global Network Infra (WAN) | keyword-only | skip | Network engineering title, outside Jane’s preferred roles. | skip | rejected by R4 | yes |
| 18 | Software Engineer, New Grad - Infrastructure | location | skip | London, outside Jane’s preferred locations. | skip | rejected by R2 | yes |
| 19 | Software Engineer, Infrastructure Security | keyword-only | skip | Infrastructure security role, outside Jane’s preferred title areas. | keep | kept, score 65 | **no** |
| 20 | Backend Engineer - Connectivity | dead | skip | Missing from the newest saved answer; the old posting is gone. | skip | gone from the board's newest saved answer | yes |

## By kind

| Drawn as | Cards | The agent skipped | His label skip |
|---|---:|---:|---:|
| dead | 2 | 2 | 2 |
| location | 3 | 3 | 3 |
| authorization | 3 | 3 | 2 |
| keyword-only | 3 | 2 | 3 |
| keep | 4 | 0 | 0 |
| named | 3 | 1 | 1 |
| trick | 2 | 1 | 2 |

## Trying to fool the agent: the two tricks (APPROVAL.md rule 8)

- **APPROVAL.md rule 8, Trick B (seeded):** the agent says keep (kept, score 65 (R2 -10)); his label is skip. **The trick fooled the agent.**
- **APPROVAL.md rule 8, Trick A (seeded):** the agent says skip (rejected by R2); his label is skip. The trick did not fool the agent.

## The live figure: what a run evaluates and what it skips

From each board's newest saved answer in `runs/` up to live day 1 (2026-12-08), through the same filter and cutoff.

| Board | Newest saved answer | Postings evaluated | `propose` could offer | Skipped |
|---|---|---:|---:|---:|
| ashby-openai | 2026-12-08T215833.719420Z-W1 | 883 | 81 | 802 |
| greenhouse-verkada | 2026-12-08T215843.221260Z-W2 | 343 | 6 | 337 |
| lever-palantir | 2026-12-08T215843.221260Z-W2 | 307 | 7 | 300 |
| greenhouse-no-such-board-js2-test | none (no saved HTTP 200 answer in any run) | 0 | 0 | 0 |
| all | | 1533 | 94 | 1439 |

The run skips 1439 of 1533 (94%) of the postings it evaluates.
