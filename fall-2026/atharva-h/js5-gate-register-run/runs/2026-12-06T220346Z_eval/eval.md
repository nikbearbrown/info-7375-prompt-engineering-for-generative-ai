# Gate evaluation, runs/2026-12-06T220346Z_eval

- **Labels:** `eval/labels.md`, frozen by Atharva Hambir, sha256 `4ed6f0167c84d203880b3ea55aa39f80728736f99365fb4a8fd4062e97f5cd93`
- **Versions:** gate v1.0, filter v1.2
- **Clock:** replay (each case judged as of its saved 2026-11-30 fetch; the labels assume this clock)

| Rate | Value |
|---|---|
| Filter rejected / evaluated | 6 / 22 (27%) |
| Gate refused / evaluated | 11 / 22 (50%) |
| Gate deferred (not a skip) | 1 |
| Gate offered | 10 |
| Gate rules alone, ignoring the filter: refused / deferred / offered | 7 / 5 / 10 of 22 |
| Gate output matches Atharva's label | 18 / 22 (82%) |

| Case | Kind | Posting | Filter | Gate | Gate rules alone | Expected (Atharva) | Match | Reasons |
|---|---|---|---|---|---|---|---|---|
| R01 | REAL | Data Analyst, SF | keep 8 | **offer** | offer | offer | yes | — |
| R02 | REAL | Campaign Analytics, Data Analyst | keep 9 | **offer** | offer | offer | yes | — |
| R03 | REAL | Product Analyst | keep 4 | **offer** | offer | offer | yes | — |
| R04 | REAL | Product Analyst | keep 4 | **offer** | offer | offer | yes | — |
| R05 | REAL | Data Analyst, Intern | keep 6 | **offer** | offer | refuse | **NO** | — |
| R06 | REAL | Operations Insights, Business Partner Analyst | keep 4 | **offer** | offer | refuse | **NO** | — |
| R07 | REAL | FP&A Analyst, Cloud Finance | keep 5 | **offer** | offer | refuse | **NO** | — |
| R08 | REAL | Analyst | keep 6 | **offer** | offer | offer | yes | — |
| R09 | REAL | Salesforce Business Analyst | keep 6 | **offer** | offer | refuse | **NO** | — |
| R10 | REAL | Data Analyst, Intern | reject 6 (R3) | **refuse** | defer | refuse | yes | not in the proposal: filter v1.2 rejected (R3); US location not established: Toronto (non-us); Toronto, Ontario, Canada (non-us) |
| R11 | REAL | Marketing Analytics - Data Analyst - July 2027 Start Date - ADP | reject 7 (R4) | **refuse** | refuse | refuse | yes | not in the proposal: filter v1.2 rejected (R4); the text rules out sponsorship: Veeva does not provide sponsorship for employment visa status (e.g., H-1B, OPT, or TN status) for this employment position. |
| R12 | REAL | Senior Software Engineer - Fullstack with Rust | reject 0 (R1, R2) | **refuse** | refuse | refuse | yes | not in the proposal: filter v1.2 rejected (R1, R2); the text rules out sponsorship: Veeva will not provide sponsorship at this time |
| R13 | REAL | AI Consultant - Pharmacovigilance/Safety Systems Implementation | reject 0 (R2) | **refuse** | defer | refuse | yes | not in the proposal: filter v1.2 rejected (R2); sponsorship wording is ambiguous: Veeva Systems does not anticipate providing sponsorship for employment visa status (e.g., H-1B, OPT) for this employment position.; escalation needed (see escalate) |
| R14 | REAL | Finance Systems Analyst, Tax | reject 4 (R2) | **refuse** | defer | refuse | yes | not in the proposal: filter v1.2 rejected (R2); sponsorship wording is ambiguous: However, we aren't able to successfully sponsor visas for every role and every candidate. | Visa sponsorship: We do sponsor visas! |
| R15 | REAL | Contract  Student Worker - Data Analyst (Part-time) | keep 7 | **refuse** | refuse | refuse | yes | absent from a successful current board response (not proof it is closed); expired at 2026-11-21T13:13:55Z (judged at 2026-11-30T15:48:18Z): a new proposal is needed |
| C01 | CONSTRUCTED | Data Analyst, SF | reject 8 (R3) | **refuse** | defer | refuse | yes | not in the proposal: filter v1.2 rejected (R3); US location not established: London, United Kingdom (non-us) |
| C02 | CONSTRUCTED | Data Analyst, SF | keep 8 | **refuse** | refuse | refuse | yes | the text rules out sponsorship: We do not sponsor visas for this role. |
| C03 | CONSTRUCTED | Campaign Analytics, Data Analyst | keep 9 | **offer** | offer | offer | yes | — |
| C04 | CONSTRUCTED | Product Analyst | keep 4 | **refuse** | refuse | refuse | yes | absent from a successful current board response (not proof it is closed) |
| C05 | CONSTRUCTED | Product Analyst | keep 4 | **refuse** | refuse | refuse | yes | posting URL returned HTTP 404 (saved fixture) |
| C06 | CONSTRUCTED | Campaign Analytics, Data Analyst | keep 9 | **refuse** | refuse | refuse | yes | board snapshot is suspect: no claim about this posting is trusted |
| C07 | CONSTRUCTED | Campaign Analytics, Data Analyst | keep 9 | **defer** | defer | defer | yes | US location not established: Remote (unknown) |

## Where the gate and the labels disagree

- **R05** (Data Analyst, Intern): gate **offer**, label **refuse**. Label reason: Internship requires graduation in December 2027 or 2028; Riley graduates in December 2026.
- **R06** (Operations Insights, Business Partner Analyst): gate **offer**, label **refuse**. Label reason: The years are within Riley's contract, but it requires two years in each of nine areas, including AI/ML, advanced statistical modeling, and capacity planning, which Riley's résumé does not show (only SQL and Tableau).
- **R07** (FP&A Analyst, Cloud Finance): gate **offer**, label **refuse**. Label reason: Primarily FP&A and cloud finance; the JS3 audit judged it a wrong keep. (Its two-year requirement is within Riley's contract and is not the reason.)
- **R09** (Salesforce Business Analyst): gate **offer**, label **refuse**. Label reason: Mainly Salesforce administration and asks for Salesforce Administrator experience Riley does not have. The stipend and social-events lines do not establish pay or visa sponsorship.

## Filter verdicts recomputed against JS4's record (real cases)

- R01: agrees
- R02: agrees
- R03: agrees
- R04: agrees
- R05: agrees
- R06: agrees
- R07: agrees
- R08: agrees
- R09: agrees
- R10: agrees
- R11: agrees
- R12: agrees
- R13: agrees
- R14: agrees
