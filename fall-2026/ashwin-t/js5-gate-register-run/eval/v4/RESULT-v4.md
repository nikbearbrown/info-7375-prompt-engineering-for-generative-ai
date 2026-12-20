# Evaluation v4 (run `2026-12-13T23-01-39Z-live`)

Written by `python3 -m agent5 eval4` from Ashwin's blind labels in [LABELS-v4.md](LABELS-v4.md) (committed first) and the run's saved decisions. Facts only. v1–v3 are unchanged.

| # | Posting | Ashwin | Agent | Agree | Mechanism | Agent's reasons |
|---:|---|---|---|---|---|---|
| 5 | `greenhouse/hubspotjobs/8044961` Associate, Corporate Development | SKIP | SKIP | yes | filter | title has no qualifying role phrase |
| 18 | `greenhouse/hubspotjobs/8175193` Principal Machine Learning Engineer | SKIP | SKIP | yes | filter | title has no qualifying role phrase; title contains excluded seniority term "principal" |
| 45 | `greenhouse/hubspotjobs/7388510` Solutions Architect  | KEEP | SKIP | **no** | filter | title has no qualifying role phrase; title contains excluded seniority term "architect" |
| 56 | `greenhouse/klaviyo/8004340003` Account Executive, Large Enterprise | SKIP | SKIP | yes | filter | title has no qualifying role phrase |
| 82 | `greenhouse/klaviyo/8182739003` Customer Success Operations Analyst | SKIP | SKIP | yes | filter | title has no qualifying role phrase |
| 88 | `greenhouse/klaviyo/8215592003` Engineering Manager - Applied AI | SKIP | SKIP | yes | filter | title has no qualifying role phrase; title contains excluded seniority term "manager" |
| 110 | `greenhouse/klaviyo/8210535003` Lead Security Engineer, Cloud Infrastructure | SKIP | SKIP | yes | filter | title has no qualifying role phrase; title contains excluded seniority term "lead" |
| 143 | `greenhouse/klaviyo/7855802003` Senior Machine Learning Engineer | SKIP | SKIP | yes | filter | title has no qualifying role phrase; title contains excluded seniority term "senior" |
| 154 | `greenhouse/klaviyo/8012938003` Senior Software Engineer - Data Automation | SKIP | SKIP | yes | filter | title contains excluded seniority term "senior" |
| 159 | `greenhouse/klaviyo/8215593003` Senior Software Engineer, Applied AI | SKIP | SKIP | yes | filter | title contains excluded seniority term "senior" |

- Agent skipped **10/10** (100%); Ashwin's labels skip 9/10.
- Agreement: 9/10. Disagreements: #45.
