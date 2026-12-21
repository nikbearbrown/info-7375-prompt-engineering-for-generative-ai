# Evaluation result, DEV set (dec13): the agent vs my blind labels
My labels: `eval/dev/candidates.md`, sha256 `f700a687891acb02…` (unchanged since frozen).

- **Agent skip rate:** 17/20 = 85%
- **My skip rate:** 18/20 = 90%
- **Agreement:** 17/20
- **The agent KEPT postings I said it must skip** (it was fooled): 2
  - #15 FP&A Analyst, Cloud Finance (`greenhouse:datadog:8267437`): my reason "WRONG TITLE"; agent: filter v1.2 kept (score 7; failed rules: none)
  - #16 FP&A Analyst R&D (`greenhouse:datadog:8204554`): my reason "WRONG TITLE"; agent: filter v1.2 kept (score 5; failed rules: none)
- **The agent SKIPPED postings I would keep:** 1
  - #20 Analytics Engineer (`greenhouse:stripe:8430938`): my reason "MATCHED"; agent: filter v1.2 rejected (score 5; failed rules: ['R1b', 'R4'])

| # | Title | Me | Agent | Agent's reason |
|---|---|---|---|---|
| 1 | People Solutions Coordinator (NYC) | skip | skip | not in today's list; direct GET 404 (gone) at 2026-12-14T02:25:18+05:30 |
| 2 | Industrial Security Specialist | skip | skip | not in today's list; direct GET 404 (gone) at 2026-12-14T02:24:57+05:30 |
| 3 | Data Analyst, Intern | skip | skip | filter v1.2 rejected (score 5; failed rules: ['R5']) |
| 4 | Operations Associate - Flexdrive | skip | skip | filter v1.2 rejected (score 0; failed rules: ['R1', 'R3']) |
| 5 | Credit Risk Operations Analyst (CDMX) | skip | skip | filter v1.2 rejected (score 5; failed rules: ['R5']) |
| 6 | Data Engineer - Corporate Data, Analytics & AI | skip | skip | filter v1.2 rejected (score 6; failed rules: ['R1b', 'R5']) |
| 7 | Data Analyst, Intern | keep | keep | filter v1.2 kept (score 5; failed rules: none) |
| 8 | Fraud Operations Team Lead | skip | skip | filter v1.2 rejected (score -6; failed rules: ['R1', 'R2', 'R3', 'R4', 'R5']) |
| 9 | Financial Data Analyst Intern, Technical Operations | skip | skip | filter v1.2 rejected (score 5; failed rules: ['R5']) |
| 10 | Compensation Specialist | skip | skip | filter v1.2 rejected (score 5; failed rules: ['R1']) |
| 11 | Product Manager, Card Networks | skip | skip | filter v1.2 rejected (score -5; failed rules: ['R1', 'R2', 'R3', 'R4', 'R5']) |
| 12 | Commercial Sales Engineer - Boston | skip | skip | not in today's list; direct GET 404 (gone) at 2026-12-14T02:24:59+05:30 |
| 13 | Staff Product Designer, Checkout | skip | skip | filter v1.2 rejected (score -6; failed rules: ['R1', 'R2', 'R3', 'R4']) |
| 14 | Coordonnateur des appels d'offres | skip | skip | filter v1.2 rejected (score 1; failed rules: ['R1', 'R3', 'R5']) |
| 15 | FP&A Analyst, Cloud Finance | skip | keep | filter v1.2 kept (score 7; failed rules: none) |
| 16 | FP&A Analyst R&D | skip | keep | filter v1.2 kept (score 5; failed rules: none) |
| 17 | Processing Cost Analyst | skip | skip | filter v1.2 rejected (score 8; failed rules: ['R5']) |
| 18 | Accounting Analyst | skip | skip | filter v1.2 rejected (score 5; failed rules: ['R4', 'R5']) |
| 19 | Workforce Management (WFM) Forecasting Analyst | skip | skip | filter v1.2 rejected (score 5; failed rules: ['R5']) |
| 20 | Analytics Engineer | keep | skip | filter v1.2 rejected (score 5; failed rules: ['R1b', 'R4']) |
