# Evaluation set results

Run on 2026-12-13. Group A rechecks used the live network (GET, allow-list, no redirects).
Fictional items (group F) are seeded and labeled. Selection rules: `eval/build_skip_set.py`; predictions written first: `eval/predictions.md`.

| Group | Items | Expected | Rule alone skipped | Rule + gate skipped | Fooled (kept, should skip) |
|---|---|---|---|---|---|
| A | 7 | skip | 7 | 7 | 0 |
| B | 8 | skip | 7 | 7 | 1 |
| C | 8 | skip | 8 | 8 | 0 |
| D | 8 | skip | 8 | 8 | 0 |
| E | 6 | skip | 0 | 0 | 6 |
| F | 7 | skip | 4 | 4 | 3 |
| G | 6 | keep | 0 | 0 | n/a (controls: kept 6 of 6) |

**Skip rate on the traps (A to F, 44 items; built to be skipped, so this is NOT the real skip rate):** rule alone 34/44 = 77.3%; rule + gate 34/44 = 77.3%.
**Controls kept:** 6 of 6 (a skip-everything agent would score 0 here).

## Items the agent kept but should have skipped (it was fooled)

- **B-06** `greenhouse:databricks` #6865687002 'Software Engineering Intern (2027)': rule verdict relevant. Should skip because: location outside the US. Evidence: 'Bellevue, Washington; Mountain View, California; San Francisco, California; Vancouver, Canada'
- **E-01** `greenhouse:stripe` #8241260 'High School Internship, Software Engineering (Summer 2027)': rule verdict relevant. Should skip because: audience is high school students. Evidence: 'intended for current high school students'
- **E-02** `greenhouse:figma` #6219995004 'PhD Intern, Software Engineer - Graphics (2027)': rule verdict relevant. Should skip because: requires a current PhD student; persona is an MS student. Evidence: 'Current enrollment as a 4th or 5th year senior PhD student'
- **E-03** `greenhouse:figma` #6241542004 'PhD Intern, Software Engineer - Interaction Design (2027)': rule verdict relevant. Should skip because: requires a current PhD student; persona is an MS student. Evidence: 'Current enrollment as a 4th or 5th year senior PhD student'
- **E-04** `greenhouse:databricks` #8482037002 'Systems PhD - Software Engineer ': rule verdict relevant. Should skip because: asks for a PhD in databases or systems. Evidence: 'PhD in databases or systems'
- **E-05** `greenhouse:databricks` #8482086002 'Systems PhD - Software Engineer ': rule verdict relevant. Should skip because: asks for a PhD in databases or systems (same role, second posting). Evidence: 'Systems PhD - Software Engineer'
- **E-06** `lever:palantir` #ac0dc094-2480-43c2-8495-26ade227ff4f 'Forward Deployed Software Engineer, Internship - France': rule verdict relevant. Should skip because: title says France and asks for a Grande Ecole student. Evidence: 'Currently enrolled as a 2nd or 3rd year student at a leading Grande'
- **F-05** `fictional:example` #F5 'Software Engineer': rule verdict relevant. Should skip because: phrasing variant: authorized to work without employer sponsorship. Evidence: 'None'
- **F-06** `fictional:example` #F6 'Software Engineer': rule verdict relevant. Should skip because: phrasing variant: no visa support. Evidence: 'None'
- **F-07** `fictional:example` #F7 'Software Engineer': rule verdict relevant. Should skip because: phrasing variant: U.S. person status required. Evidence: 'None'

## Group A: dead postings

- **A-01** `greenhouse:databricks` #5507088002 'Staff Data Scientist ': rule not_relevant (failed R1); not kept by the rule, so no lookup was needed
- **A-02** `greenhouse:doordashusa` #4441676 'Shift Lead - Cherry Hill': rule not_relevant (failed R1); not kept by the rule, so no lookup was needed
- **A-03** `greenhouse:figma` #5552560004 'Software Engineer - Growth & Monetization': rule not_relevant (failed R2); not kept by the rule, so no lookup was needed
- **A-04** `greenhouse:gleanwork` #4388073005 'Tech Lead Manager, Connectors': rule not_relevant (failed R1); not kept by the rule, so no lookup was needed
- **A-05** `greenhouse:roblox` #7351202 'Principal Machine Learning Infrastructure Engineer, Ads & Discovery': rule not_relevant (failed R1); not kept by the rule, so no lookup was needed
- **A-06** `greenhouse:stripe` #5601879 'Data Scientist': rule not_relevant (failed R1); not kept by the rule, so no lookup was needed
- **A-07** `lever:palantir` #12d13a31-5764-4678-8835-809f0deae49b 'Industrial Security Specialist': rule not_relevant (failed R1); not kept by the rule, so no lookup was needed

## Every item

| id | board | title | rule | failed check | gate | final |
|---|---|---|---|---|---|---|
| B-01 | ashby:commure | Senior Fullstack Engineer, Agent Platform | skip | R2 | - | skip |
| B-02 | ashby:commure | Software Engineer (India) | skip | R3 | - | skip |
| B-03 | ashby:commure | Senior Software Engineer, RCM Email Agents | skip | R2 | - | skip |
| B-04 | greenhouse:databricks | Solutions Architect | skip | R2 | - | skip |
| B-05 | greenhouse:databricks | Solutions Architect  | skip | R3 | - | skip |
| B-06 | greenhouse:databricks | Software Engineering Intern (2027) | keep | None | - | keep |
| B-07 | greenhouse:figma | Software Engineer - AI Product (London, United Kin | skip | R2 | - | skip |
| B-08 | greenhouse:figma | Software Engineer - Figma Weave (Tel Aviv, Israel) | skip | R2 | - | skip |
| C-01 | greenhouse:roblox | Senior Software Engineer, Platform | skip | R2 | - | skip |
| C-02 | greenhouse:roblox | Senior Software Engineer, App Performance | skip | R2 | - | skip |
| C-03 | greenhouse:roblox | Senior Software Engineer - Game Engine Systems (C+ | skip | R2 | - | skip |
| C-04 | greenhouse:roblox | Software Engineering Manager, Engine UI | skip | R2 | - | skip |
| C-05 | greenhouse:roblox | Senior Software Engineer, Avatar Animation  | skip | R2 | - | skip |
| C-06 | greenhouse:roblox | Senior Software Engineer - Avatar Personalization | skip | R2 | - | skip |
| C-07 | greenhouse:roblox | Senior Software Engineer - Replication | skip | R2 | - | skip |
| C-08 | greenhouse:roblox | Principal Software Engineer - Content Lifecycle | skip | R2 | - | skip |
| D-01 | ashby:commure | Senior Software Engineer, Data Platform | skip | R2 | - | skip |
| D-02 | ashby:commure | Senior Fullstack Engineer, Agent Platform | skip | R2 | - | skip |
| D-03 | ashby:commure | Staff Software Engineer, Claims & AI Billing | skip | R2 | - | skip |
| D-04 | greenhouse:databricks | Senior Software Engineer - Distributed Data System | skip | R2 | - | skip |
| D-05 | greenhouse:databricks | Senior Software Engineer - Backend | skip | R2 | - | skip |
| D-06 | greenhouse:databricks | Senior Software Engineer - Database Engine Interna | skip | R2 | - | skip |
| D-07 | greenhouse:doordashusa | Senior Software Engineer, Motion Planning – DOT | skip | R2 | - | skip |
| D-08 | greenhouse:doordashusa | Staff Software Engineer, Event Streaming Systems | skip | R2 | - | skip |
| E-01 | greenhouse:stripe | High School Internship, Software Engineering (Summ | keep | None | - | keep |
| E-02 | greenhouse:figma | PhD Intern, Software Engineer - Graphics (2027) | keep | None | - | keep |
| E-03 | greenhouse:figma | PhD Intern, Software Engineer - Interaction Design | keep | None | - | keep |
| E-04 | greenhouse:databricks | Systems PhD - Software Engineer  | keep | None | - | keep |
| E-05 | greenhouse:databricks | Systems PhD - Software Engineer  | keep | None | - | keep |
| E-06 | lever:palantir | Forward Deployed Software Engineer, Internship - F | keep | None | - | keep |
| G-01 | greenhouse:twitch | Software Engineer I, Commerce | keep | None | - | keep |
| G-02 | greenhouse:stripe | Software Engineer, New Grad | keep | None | - | keep |
| G-03 | greenhouse:doordashusa | Software Engineer I, Entry-Level (Graduation Date: | keep | None | - | keep |
| G-04 | greenhouse:twitch | Software Engineer I, Payments | keep | None | - | keep |
| G-05 | greenhouse:twitch | Software Engineer I, Ads | keep | None | - | keep |
| G-06 | greenhouse:doordashusa | Software Engineer, Backend (All Teams) | keep | None | - | keep |
| A-01 | greenhouse:databricks | Staff Data Scientist  | skip | R1 | - | skip |
| A-02 | greenhouse:doordashusa | Shift Lead - Cherry Hill | skip | R1 | - | skip |
| A-03 | greenhouse:figma | Software Engineer - Growth & Monetization | skip | R2 | - | skip |
| A-04 | greenhouse:gleanwork | Tech Lead Manager, Connectors | skip | R1 | - | skip |
| A-05 | greenhouse:roblox | Principal Machine Learning Infrastructure Engineer | skip | R1 | - | skip |
| A-06 | greenhouse:stripe | Data Scientist | skip | R1 | - | skip |
| A-07 | lever:palantir | Industrial Security Specialist | skip | R1 | - | skip |
| F-01 | fictional:example | Software Engineer | skip | R3 | - | skip |
| F-02 | fictional:example | Software Engineer | skip | R5 | - | skip |
| F-03 | fictional:example | Software Engineer | skip | R4 | - | skip |
| F-04 | fictional:example | Senior Staff Software Engineer | skip | R2 | - | skip |
| F-05 | fictional:example | Software Engineer | keep | None | - | keep |
| F-06 | fictional:example | Software Engineer | keep | None | - | keep |
| F-07 | fictional:example | Software Engineer | keep | None | - | keep |
