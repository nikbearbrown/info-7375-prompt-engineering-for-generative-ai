# Evaluation result, HELDOUT set (dec21): the agent vs my blind labels
My labels: `eval/heldout/candidates.md`, sha256 `06ff875da53770ac…` (unchanged since frozen).

- **Agent skip rate:** 11/12 = 92%
- **My skip rate:** 11/12 = 92%
- **Agreement:** 10/12
- **The agent KEPT postings I said it must skip** (it was fooled): 1
  - #9 Finance & Strategy Analyst Rotational Program (`greenhouse:stripe:8325189`): my reason "This is a finance and strategy role rather than my target data analytics roles."; agent: filter v1.2 kept (score 6; failed rules: none)
- **The agent SKIPPED postings I would keep:** 1
  - #11 Customer Success Operations Analyst (`greenhouse:klaviyo:8182739003`): my reason "This role could involve relevant data analysis and is available in Boston. I would keep it for further review."; agent: filter v1.2 rejected (score 4; failed rules: ['R4'])

| # | Title | Me | Agent | Agent's reason |
|---|---|---|---|---|
| 1 | Key Accounts Executive | skip | skip | filter v1.2 rejected (score -3; failed rules: ['R1', 'R3', 'R4']) |
| 2 | Global Mobility and Immigration Program Lead | skip | skip | not in today's list; direct GET 404 (gone) at 2026-12-21T06:21:33+05:30 |
| 3 | Business Systems Engineer Intern, Finance Technology (Summer 2027) | skip | skip | filter v1.2 rejected (score 4; failed rules: ['R1', 'R1b', 'R5']) |
| 4 | Commercial Account Executive - Sao Paulo (Portuguese Speaking) | skip | skip | not in today's list; direct GET 404 (gone) at 2026-12-21T06:21:33+05:30 |
| 5 | Backend Software Engineer - Application Development | skip | skip | filter v1.2 rejected (score 1; failed rules: ['R1', 'R1b', 'R3', 'R5']) |
| 6 | Industrialization Engineer Intern (Summer 2027) | skip | skip | filter v1.2 rejected (score 4; failed rules: ['R1', 'R1b', 'R5']) |
| 7 | Senior Product Marketing Manager | skip | skip | filter v1.2 rejected (score -6; failed rules: ['R1', 'R2', 'R3', 'R4']) |
| 8 | FP&A Analyst GTM | skip | skip | filter v1.2 rejected (score 4; failed rules: ['R3']) |
| 9 | Finance & Strategy Analyst Rotational Program | skip | keep | filter v1.2 kept (score 6; failed rules: none) |
| 10 | Stagiaire en ingénierie de la qualité terrain, matériel (été 2027) | skip | skip | filter v1.2 rejected (score 4; failed rules: ['R1', 'R5']) |
| 11 | Customer Success Operations Analyst | keep | skip | filter v1.2 rejected (score 4; failed rules: ['R4']) |
| 12 | Stagiaire en ingénierie d'industrialisation (été 2027) | skip | skip | filter v1.2 rejected (score 4; failed rules: ['R1', 'R5']) |
