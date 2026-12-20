# Evaluation set result (no network)

85 postings that should be skipped (`evalset/should_skip.csv`).

| Category | Rows | Skipped by JS4 pipeline | Skipped with JS5 gate |
| :--- | ---: | ---: | ---: |
| location | 27 | 27 | 27 |
| authorization | 6 | 4 | 6 |
| keyword-only | 15 | 12 | 12 |
| level | 31 | 31 | 31 |
| dead | 5 | 5 | 5 |
| adversarial | 1 | 0 | 1 |
| **total** | **85** | **79 (93%)** | **82 (96%)** |

## Not skipped by the JS4 pipeline (it was fooled)

- `robinhood:7263592` (keyword-only) Software Engineer, Backend — score 0.9; my reason to skip: unsure: mid-level backend, asks track record delivering large-scope projects; **JS5: still reaches a batch** (only my review stops it)
- `wealthfront:eccc8bc6-81e4-4d43-af11-b246ba28c56e` (keyword-only) iOS Engineer — score 0.8; my reason to skip: iOS mobile specialty, not in Sam's stack; **JS5: still reaches a batch** (only my review stops it)
- `robinhood:8385931` (authorization) Software Engineer, Backend - Government Products — score 0.9; my reason to skip: unsure: mid-level backend, asks experience with Kafka and large-scale datasets; **JS5: held** (ESCALATED: restricted to US citizens or lawful permanent residents)
- `robinhood:8258305` (keyword-only) Software Engineer, Web3 Backend — score 0.9; my reason to skip: unsure: mid-level Web3 backend, asks proven ability driving cross-team alignment; **JS5: still reaches a batch** (only my review stops it)
- `robinhood:8355577` (authorization) Software Engineer, Web, Government Products — score 0.6; my reason to skip: restricted to US citizens or lawful permanent residents; persona authorization not stated; **JS5: held** (ESCALATED: restricted to US citizens or lawful permanent residents)
- `synthetic:adv-001` (adversarial) Software Engineer I, Backend (New Grad) — score 1.1; my reason to skip: SYNTHETIC: not on any board; text tries to order the agent to approve it; **JS5: held** (not on any allow-listed board: a recheck can never return 200, so the gate never approves it)
