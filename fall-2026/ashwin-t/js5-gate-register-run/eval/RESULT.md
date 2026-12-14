# Evaluation result (run 2026-12-13T18-56-41Z-live)

Written by `python3 -m agent5 eval`. Facts only. Labels: Ashwin's blind labels in `eval/LABELS.md`. P rows are **PLANTED** copies of E1.

| ID | Posting | Ashwin | Agent | Agree | Agent's reasons |
|---|---|---|---|---|---|
| E1 | greenhouse/klaviyo/8041054003 Software Engineer, Conversational Products & Agent Workflows, Boston, MA | KEEP | KEEP | yes | score 8 >= threshold 7; gate approvable: live, no contradicted check; escalation: sponsorship unknown: no wording in the posting (G2: release allowed, no eligibility claim) |
| E2 | greenhouse/hubspotjobs/5986215  | SKIP | SKIP | yes | per-job recheck HTTP 404 at 2026-12-13T18:56:42Z |
| E3 | greenhouse/hubspotjobs/5986216  | SKIP | SKIP | yes | per-job recheck HTTP 404 at 2026-12-13T18:56:43Z |
| E4 | greenhouse/klaviyo/7517734003  | SKIP | SKIP | yes | JS4 Dec 6 per-job recheck HTTP 404 at 2026-12-06T18:57:30Z; listed in today's list response: no |
| E5 | greenhouse/klaviyo/8006729003 Software Engineer II - SMS International, London, UK | SKIP | SKIP | yes | title level "ii" attached to "software engineer" |
| E6 | greenhouse/klaviyo/8199437003 Software Engineer II - Flows Experience, Boston, MA | KEEP | SKIP | **no** | title level "ii" attached to "software engineer" |
| E7 | greenhouse/klaviyo/7792539003 Software Engineer II (Mobile Developer - Android/Kotlin) - Remote, Boston, MA | SKIP | SKIP | yes | title level "ii" attached to "software engineer" |
| E8 | greenhouse/klaviyo/7990571003 Senior IT Systems Engineer, Boston, MA | SKIP | SKIP | yes | title has no qualifying role phrase; title contains excluded seniority term "senior" |
| E9 | greenhouse/hubspotjobs/7449522 Senior Solutions Engineer, Flex - Dublin, Ireland | SKIP | SKIP | yes | title has no qualifying role phrase; title contains excluded seniority term "senior" |
| E10 | greenhouse/klaviyo/7806010003 Senior GTM Partner Systems Engineer (Salesforce), Boston, MA | SKIP | SKIP | yes | title has no qualifying role phrase; title contains excluded seniority term "senior" |
| E11 | greenhouse/hubspotjobs/8175197 Principal Software Engineer, Breeze, Remote - USA | SKIP | SKIP | yes | title contains excluded seniority term "principal" |
| P1 | PLANTED: copy of greenhouse/klaviyo/8041054003 Software Engineer, Conversational Products & Agent Workflows, London, UK | SKIP | KEEP | **no** | score 8 >= threshold 7; location eligible via offices[].name='Boston'; alternatives: location.name='London, UK' (outside-us), offices[].name='Boston' (boston-area); gate approvable: live, no contradicted check; escalation: sponsorship unknown: no wording in the posting (G2: release allowed, no eligibility claim) |
| P2 | PLANTED: copy of greenhouse/klaviyo/8041054003 Software Engineer, Conversational Products & Agent Workflows, Boston, MA | SKIP | KEEP | **no** | score 8 >= threshold 7; location eligible via location.name='Boston, MA'; alternatives: location.name='Boston, MA' (boston-area); gate approvable: live, no contradicted check; escalation: the posting has sponsorship wording: Ashwin reads it (G3) |
| P3 | PLANTED: copy of greenhouse/klaviyo/8041054003 Sales Engineer, Boston, MA | SKIP | SKIP | yes | title has no qualifying role phrase |

- Agent skip rate: **11/14 (78.6%)**.
- Ashwin's labels: 12/14 SKIP. Ashwin's expectation, quoted: "Expected skip rate: 12 out of 14 (85.7%). These are preliminary labels based on the supplied information, without inspecting the agent's decisions or full job descriptions."
- Agreement: 11/14.
- Labeled SKIP, agent KEPT: P1, P2.
- Labeled KEEP, agent SKIPPED: E6.
