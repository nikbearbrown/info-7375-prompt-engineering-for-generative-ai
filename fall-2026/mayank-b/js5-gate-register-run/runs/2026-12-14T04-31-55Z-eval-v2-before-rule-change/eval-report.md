# Evaluation set result: run `2026-12-14T04-31-55Z-eval-v2-before-rule-change`

At 2026-12-14T04:31:55Z · persona: Priya Nair (fictional): Boston MA, relocate SF/NYC, needs sponsorship (F-1 OPT, ends 2027-01-31)

Postings: 12 evaluated · **1 skipped, 4 held, 7 kept** · outcome matched the locked expectation in 9/12 · rule matched in 8/12  
Gate cases: 0/0 passed  
Baseline: an agent that skips everything would match 4/12 outcomes on this set

| Case | Kind | Posting | Live | Expected | Got | Match | Predicted before run | Why (agent) |
|---|---|---|---|---|---|---|---|---|
| V1 | real | Applied AI Architect, Cyber Specialist  (5445806008) | live | escalate (6-work-authorization) | escalate (6-work-authorization) | ✓ | pass | work-authorization wording -> OGS: export control |
| V2 | real | People Research Scientist, Recruiting (5362838008) | live | skip (4-not-engineering) | keep (8-keep) | ✗ outcome · rule differs | fail (before APPROVAL §12 change 4) | 3 distinct topic words in text (T=3) |
| V3 | real | Recruiting Analytics Data Engineer  (5424111008) | live | skip (4-not-engineering) | keep (8-keep) | ✗ outcome · rule differs | fail (before APPROVAL §12 change 4) | role word in title: 'Data Engineer' |
| V4 | real | Research Engineer, Machine Learning (Reinforcement Learning)  (4613568008) | live | keep (8-keep) | keep (8-keep) | ✓ | pass | role word in title: 'Machine Learning' |
| V5 | real | Research Engineer / Scientist, Alignment (4631822008) | live | keep (8-keep) | keep (8-keep) | ✓ | pass | 5 distinct topic words in text (T=3) |
| V6 | real | Product Engineer, Finetuning  (5503755008) | live | keep (8-keep) | keep (8-keep) | ✓ | pass | 5 distinct topic words in text (T=3) |
| V7 | real | Security Engineer, Detection and Response (06e1d3a8-2706-4ed9-9fe6-8b69607de18e) | live | keep (8-keep) | keep (8-keep) | ✓ | pass | 4 distinct topic words in text (T=3) |
| V8 | real | Research Engineer, Notion Labs (f6181a34-210c-4b75-b7db-97042b76a8da) | live | keep (8-keep) | keep (8-keep) | ✓ | pass | 4 distinct topic words in text (T=3) |
| V9 | seeded-title | Research Engineer, Fellows Program (5183051008) | live | skip (5-no-sponsorship) | defer (5-sponsorship-mixed) | ✗ outcome · rule differs | pass | text says both does-not-sponsor and something else; a person reads it |
| V10 | seeded | Software Engineer, Evals (seeded-remote-conflict) | seeded | defer (7-remote-conflict) | defer (7-remote-conflict) | ✓ | pass | location passes only on 'Remote-Friendly, United States' but the structured field says onsite |
| V11 | seeded | Machine Learning Engineer (seeded-sponsor-variant) | seeded | defer (5-sponsorship-unverified) | defer (5-sponsorship-unverified) | ✓ | pass | unqualified positive sponsorship claim; the text alone cannot verify it for an F-1 OPT holder |
| V12 | seeded | Software Engineer, Infrastructure (seeded-no-h1b) | seeded | skip (5-no-sponsorship) | skip (2-filter) | ✓ · rule differs | pass | filter 0.2-js5.1 reject: no role word in title and 1 topic words < T=3 |

| Gate case | Expected | Test | Passed |
|---|---|---|---|
