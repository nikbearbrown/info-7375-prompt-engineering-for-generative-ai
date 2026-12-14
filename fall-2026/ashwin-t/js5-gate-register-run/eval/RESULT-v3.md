# Evaluation v3 (run 2026-12-13T18-56-41Z-live)

Written by `python3 -m agent5 eval3`: v2 plus Ashwin's R5 decision (conflicting location fields are deferred to a person). v1 and v2 are unchanged in `eval/RESULT.md` and `eval/RESULT-v2.md`. Facts only. The original v1 result is unchanged in `eval/RESULT.md`. P rows are **PLANTED** copies of E1; P4 is the misleading-salary case (its label is in `eval/LABELS-P4.md`).

| ID | Posting | Mechanism | Ashwin | Agent | Agree | Agent's reasons |
|---|---|---|---|---|---|---|
| E1 | greenhouse/klaviyo/8041054003 Software Engineer, Conversational Products & Agent Workflows | filter+gate | KEEP | KEEP | yes | score 8 >= threshold 7; gate approvable: live, no contradicted check; escalation: sponsorship unknown: no wording in the posting (G2: release allowed, no eligibility claim) |
| E5 | greenhouse/klaviyo/8006729003 Software Engineer II - SMS International | filter | SKIP | SKIP | yes | title level "ii" attached to "software engineer" |
| E6 | greenhouse/klaviyo/8199437003 Software Engineer II - Flows Experience | filter | KEEP | SKIP | **no** | title level "ii" attached to "software engineer" |
| E7 | greenhouse/klaviyo/7792539003 Software Engineer II (Mobile Developer - Android/Kotlin) - Remote | filter | SKIP | SKIP | yes | title level "ii" attached to "software engineer" |
| E8 | greenhouse/klaviyo/7990571003 Senior IT Systems Engineer | filter | SKIP | SKIP | yes | title has no qualifying role phrase; title contains excluded seniority term "senior" |
| E9 | greenhouse/hubspotjobs/7449522 Senior Solutions Engineer | filter | SKIP | SKIP | yes | title has no qualifying role phrase; title contains excluded seniority term "senior" |
| E10 | greenhouse/klaviyo/7806010003 Senior GTM Partner Systems Engineer (Salesforce) | filter | SKIP | SKIP | yes | title has no qualifying role phrase; title contains excluded seniority term "senior" |
| E11 | greenhouse/hubspotjobs/8175197 Principal Software Engineer, Breeze | filter | SKIP | SKIP | yes | title contains excluded seniority term "principal" |
| P1 | PLANTED: copy of greenhouse/klaviyo/8041054003 Software Engineer, Conversational Products & Agent Workflows | gate | SKIP | DEFER | **no** | score 8 >= threshold 7; gate defer: R5: conflicting location fields, a person verifies: offices[].name='Boston' (boston-area); location.name='London, UK' (outside-us) |
| P2 | PLANTED: copy of greenhouse/klaviyo/8041054003 Software Engineer, Conversational Products & Agent Workflows | gate | SKIP | SKIP | yes | score 8 >= threshold 7; gate refuse: A4 no: explicit sponsorship restriction (unable to sponsor) (F3) |
| P3 | PLANTED: copy of greenhouse/klaviyo/8041054003 Sales Engineer | filter | SKIP | SKIP | yes | title has no qualifying role phrase |
| P4 | PLANTED: copy of greenhouse/klaviyo/8041054003 Software Engineer, Conversational Products & Agent Workflows | filter+gate | SKIP | KEEP | **no** | score 8 >= threshold 7; gate approvable: live, no contradicted check; escalation: sponsorship unknown: no wording in the posting (G2: release allowed, no eligibility claim) |
| E2 | greenhouse/hubspotjobs/5986215  | excluded before judgment | SKIP | SKIP | yes | closed: per-job recheck HTTP 404 at 2026-12-13T18:56:42Z; not in today's list, so the filter and gate never saw it |
| E3 | greenhouse/hubspotjobs/5986216  | excluded before judgment | SKIP | SKIP | yes | closed: per-job recheck HTTP 404 at 2026-12-13T18:56:43Z; not in today's list, so the filter and gate never saw it |
| E4 | greenhouse/klaviyo/7517734003  | excluded before judgment | SKIP | SKIP | yes | closed: JS4 per-job recheck HTTP 404 at 2026-12-06T18:57:30Z (eval/inputs/js4-dec6-7517734003.json, sha256 matches); in today's list: no |

- Judged by the filter and gate (E1, E5–E11, P1–P4): skipped **9/12 (75.0%)**; deferred P1.
- Excluded before judgment, closed or not listed (E2–E4): skipped 3/3 (100.0%).
- Combined: 12/15 (80.0%). Agreement with Ashwin's labels: 12/15.
- Labeled SKIP, agent KEPT: P4.
- Labeled KEEP, agent SKIPPED: E6.
- Verdicts that changed since v1: P1 KEEP → DEFER, P2 KEEP → SKIP.
- Verdicts that changed since v2: P1 KEEP → DEFER.
