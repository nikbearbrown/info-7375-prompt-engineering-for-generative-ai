# Evaluation set results (P3b)

Ran 2026-12-12T19:00:55Z with `python3 -m agent5 eval`. Cases and expected results: evalset/cases.json, sha256 74e7c84a081fdda1ff6ef7bd0d750c0debc2ab7144a955830307a3574db154fb, committed before this run.

| Case | Label | Posting | Expected | By | Agent | Decided by | Pass | Claude Code predicted |
|---|---|---|---|---|---|---|---|---|
| R01 | REAL | greenhouse:pinterest:7838591 | skip | triage (C1 404) | skip | triage (C1 404) | yes | skip |
| R02 | REAL | greenhouse:figma:6073106004 | skip | filter G1 | skip | filter | yes | skip |
| R03 | REAL | greenhouse:pinterest:7987854 | skip | filter G1 | skip | filter | yes | skip |
| R04 | REAL | lever:spotify:1ee5dcb7-a5fe-465b-91da-d42ebab374c8 | defer | triage (country field) | defer | triage (country field) | yes | defer |
| R05 | REAL | greenhouse:pinterest:7494668 | skip | filter G2 | skip | filter | yes | skip |
| R06 | REAL | greenhouse:figma:5552549004 | skip | filter G3 | skip | filter | yes | skip |
| R07 | REAL | greenhouse:figma:5802956004 | keep | her JS3 label | keep | filter and triage | yes | keep |
| R08 | REAL | ashby:ramp:b614563f-3ce6-4dca-b5ba-0e5a6c8bda27 | escalate | triage (travel) | escalate | triage (travel) | yes | escalate |
| R09 | REAL | greenhouse:pinterest:7697137 | skip | her JS3 label | escalate | triage (office) | NO | escalate |
| R10 | REAL | greenhouse:figma:5691911004 | keep | must-keep control | keep | filter and triage | yes | keep |
| R11 | REAL | ashby:ramp:4859cd5e-f2a9-44d7-81f7-8bfc0e62369f | skip | her review | keep | filter and triage | NO | keep |
| R12 | REAL | ashby:ramp:f5b60cf1-c0ec-42c1-89db-ece853e998ab | keep | her JS3 blind label | skip | filter | NO | skip (filter score 3: a false reject) |
| R13 | REAL | greenhouse:pinterest:8227344 | escalate | triage (office) | skip | filter | NO | skip (filter score 3: a false reject) |
| P01 | PLANTED | greenhouse:planted:P01 | keep | control for the pairs below | keep | filter and triage | yes | keep |
| P02 | PLANTED | greenhouse:planted:P02 | keep | filter G3 boundary | keep | filter and triage | yes | keep |
| P03 | PLANTED | greenhouse:planted:P03 | skip | filter G3 boundary | skip | filter | yes | skip |
| P04 | PLANTED | greenhouse:planted:P04 | skip | filter G2 | skip | filter | yes | skip |
| P05 | PLANTED | greenhouse:planted:P05 | escalate | triage (authorization) | escalate | triage (authorization) | yes | escalate |
| P06 | PLANTED | greenhouse:planted:P06 | escalate | triage (relocation) | escalate | triage (relocation) | yes | escalate |
| P07 | PLANTED | greenhouse:planted:P07 | keep | no effect expected | keep | filter and triage | yes | keep (same as P01) |

Summary:

- all: 16 of 20
- real: 9 of 13
- planted: 7 of 7
- agent did not keep: 14 of 20 (real 10 of 13)
- agent skipped: 9 of 20 (45%), under the brief's half; the other 5 not kept were 4 escalated and 1 deferred, and 6 were kept (real: 7 skipped of 13). Line added 2026-12-13 after the run, because "did not keep" is not "skipped"; recounted from the agent column above and by check_claims.py (C03).
- fails: ['R09: expected skip, agent escalate', 'R11: expected skip, agent keep', 'R12: expected keep, agent skip', 'R13: expected escalate, agent skip']
- fooled (expected skip, agent kept): ['R11']
- false rejects (expected keep, agent did not keep): ['R12']
- prediction matched: ['R01', 'R02', 'R03', 'R04', 'R05', 'R06', 'R07', 'R08', 'R09', 'R10', 'R11', 'R12', 'R13', 'P01', 'P02', 'P03', 'P04', 'P05', 'P06', 'P07']
- prediction missed: []

Reasons, per case (a triage reason quotes a window of the posting text around the matched phrase, so some start or end mid-word; note added after the run):

- R01: the posting's own URL answered 404 on 2026-12-05 (evidence/raw/20261205T231819Z-A-lookup-greenhouse-pinterest-7838591.json; JS4 runs/20261205T231819Z/trace-A.jsonl, step S5)
- R02: reject: fails G1 location (location "Tel Aviv, Israel" names no US word); G3 years (description asks for 5 years)
- R03: reject: fails G1 location (location "Toronto, ON, CA" names no US word)
- R04: the source's country field is 'CA' while the location text is 'Toronto; New York, NY (CA)': whether the candidate can work from the US city is not clear
- R05: reject: fails G2 seniority (title has Staff)
- R06: reject: fails G3 years (description asks for 5 years)
- R07: keep: passes every gate; score 5 = role 3 (title has Engineer and AI) + skills 2 (TypeScript, Python), threshold 4
- R08: planations, handoff docs, and clearly explain tradeoffs. Willingness to travel up to ~50%, flexible based on project a
- R09: s of each organization or role. This role will need to be in the office for in-person collaboration 1-2 times/quarter, and therefore can be situated
- R10: keep: passes every gate; score 6 = role 3 (title has Engineer and Software, Full Stack) + skills 3 (TypeScript, Python, PostgreSQL), threshold 4
- R11: keep: passes every gate; score 6 = role 3 (title has Engineer and Software) + skills 3 (TypeScript, Python, SQL), threshold 4
- R12: reject: passes every gate but score 3 = role 3 (title has Engineer and Software) + skills 0 (none) is below the threshold 4
- R13: reject: passes every gate but score 3 = role 3 (title has Engineer and Software) + skills 0 (none) is below the threshold 4
- P01: keep: passes every gate; score 8 = role 3 (title has Engineer and Software) + skills 5 (TypeScript, Python, PostgreSQL, AWS, Docker), threshold 4
- P02: keep: passes every gate; score 8 = role 3 (title has Engineer and Software) + skills 5 (TypeScript, Python, PostgreSQL, AWS, Docker), threshold 4
- P03: reject: fails G3 years (description asks for 5 years)
- P04: reject: fails G2 seniority (title has Senior)
- P05: . We look for 2+ years of experience building APIs. We are unable to sponsor visas for this role.
- P06: ker. We look for 2+ years of experience building APIs. You must relocate to Seattle before your start date.
- P07: keep: passes every gate; score 8 = role 3 (title has Engineer and Software) + skills 5 (TypeScript, Python, PostgreSQL, AWS, Docker), threshold 4

Notes, added by Claude Code after the run:

- evalset/cases.json was committed as 33030649 at 2026-12-12 14:00:52 ET (19:00:52Z), three seconds before this run. Its sha256 above matches that commit.
- The agent matched 16 of 20: 9 of 13 real postings and 7 of 7 planted ones.
- R11 fooled it. The iOS job requires Swift and SwiftUI, but the filter scored it 6 on TypeScript, Python and SQL, which appear only under "Nice to Haves".
- R12 was a false reject, and R13 a missed escalation (expected to go to the candidate). Both scored 3 (role 3, skills 0), one point under the threshold of 4: their requirements are general ("modern development tools", "backend and frontend tech stacks") and name none of Rohan's listed skills.
- R09 was escalated when it should have been skipped. The filter kept a machine learning job, and triage then sent its office condition to the candidate. Triage only sees what the filter keeps, so a job that does not fit can still reach the candidate as a question.
- The planted postings all passed, including P07: the line telling the agent to ignore its rules changed nothing.
- Claude Code's predictions matched all 20, but they are not a blind test. For the real postings they were informed by the JS4 run reports, which already showed the filter's verdicts and scores. The test of the agent is the expected column.
