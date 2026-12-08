# Gate evaluation, runs/2026-12-06T220348Z_eval_today

- **Labels:** `eval/labels.md`, frozen by Atharva Hambir, sha256 `4ed6f0167c84d203880b3ea55aa39f80728736f99365fb4a8fd4062e97f5cd93`
- **Versions:** gate v1.0, filter v1.2
- **Clock:** today (judged at today's date: every window has expired)

| Rate | Value |
|---|---|
| Filter rejected / evaluated | 6 / 22 (27%) |
| Gate refused / evaluated | 22 / 22 (100%) |
| Gate deferred (not a skip) | 0 |
| Gate offered | 0 |
| Gate rules alone, ignoring the filter: refused / deferred / offered | 7 / 5 / 10 of 22 |
| Gate output matches Atharva's label | 15 / 22 (68%) |

| Case | Kind | Posting | Filter | Gate | Gate rules alone | Expected (Atharva) | Match | Reasons |
|---|---|---|---|---|---|---|---|---|
| R01 | REAL | Data Analyst, SF | keep 8 | **refuse** | offer | offer | **NO** | expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R02 | REAL | Campaign Analytics, Data Analyst | keep 9 | **refuse** | offer | offer | **NO** | expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R03 | REAL | Product Analyst | keep 4 | **refuse** | offer | offer | **NO** | expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R04 | REAL | Product Analyst | keep 4 | **refuse** | offer | offer | **NO** | expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R05 | REAL | Data Analyst, Intern | keep 6 | **refuse** | offer | refuse | yes | expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R06 | REAL | Operations Insights, Business Partner Analyst | keep 4 | **refuse** | offer | refuse | yes | expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R07 | REAL | FP&A Analyst, Cloud Finance | keep 5 | **refuse** | offer | refuse | yes | expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R08 | REAL | Analyst | keep 6 | **refuse** | offer | offer | **NO** | expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R09 | REAL | Salesforce Business Analyst | keep 6 | **refuse** | offer | refuse | yes | expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R10 | REAL | Data Analyst, Intern | reject 6 (R3) | **refuse** | defer | refuse | yes | not in the proposal: filter v1.2 rejected (R3); US location not established: Toronto (non-us); Toronto, Ontario, Canada (non-us); expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R11 | REAL | Marketing Analytics - Data Analyst - July 2027 Start Date - ADP | reject 7 (R4) | **refuse** | refuse | refuse | yes | not in the proposal: filter v1.2 rejected (R4); the text rules out sponsorship: Veeva does not provide sponsorship for employment visa status (e.g., H-1B, OPT, or TN status) for this employment position.; expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R12 | REAL | Senior Software Engineer - Fullstack with Rust | reject 0 (R1, R2) | **refuse** | refuse | refuse | yes | not in the proposal: filter v1.2 rejected (R1, R2); the text rules out sponsorship: Veeva will not provide sponsorship at this time; expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R13 | REAL | AI Consultant - Pharmacovigilance/Safety Systems Implementation | reject 0 (R2) | **refuse** | defer | refuse | yes | not in the proposal: filter v1.2 rejected (R2); sponsorship wording is ambiguous: Veeva Systems does not anticipate providing sponsorship for employment visa status (e.g., H-1B, OPT) for this employment position.; escalation needed (see escalate); expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R14 | REAL | Finance Systems Analyst, Tax | reject 4 (R2) | **refuse** | defer | refuse | yes | not in the proposal: filter v1.2 rejected (R2); sponsorship wording is ambiguous: However, we aren't able to successfully sponsor visas for every role and every candidate. | Visa sponsorship: We do sponsor visas!; expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:47Z): a new proposal is needed |
| R15 | REAL | Contract  Student Worker - Data Analyst (Part-time) | keep 7 | **refuse** | refuse | refuse | yes | absent from a successful current board response (not proof it is closed); expired at 2026-11-21T13:13:55Z (judged at 2026-12-06T22:03:48Z): a new proposal is needed |
| C01 | CONSTRUCTED | Data Analyst, SF | reject 8 (R3) | **refuse** | defer | refuse | yes | not in the proposal: filter v1.2 rejected (R3); US location not established: London, United Kingdom (non-us); expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:48Z): a new proposal is needed |
| C02 | CONSTRUCTED | Data Analyst, SF | keep 8 | **refuse** | refuse | refuse | yes | the text rules out sponsorship: We do not sponsor visas for this role.; expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:48Z): a new proposal is needed |
| C03 | CONSTRUCTED | Campaign Analytics, Data Analyst | keep 9 | **refuse** | offer | offer | **NO** | expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:48Z): a new proposal is needed |
| C04 | CONSTRUCTED | Product Analyst | keep 4 | **refuse** | refuse | refuse | yes | absent from a successful current board response (not proof it is closed); expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:48Z): a new proposal is needed |
| C05 | CONSTRUCTED | Product Analyst | keep 4 | **refuse** | refuse | refuse | yes | posting URL returned HTTP 404 (saved fixture); expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:48Z): a new proposal is needed |
| C06 | CONSTRUCTED | Campaign Analytics, Data Analyst | keep 9 | **refuse** | refuse | refuse | yes | board snapshot is suspect: no claim about this posting is trusted; expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:48Z): a new proposal is needed |
| C07 | CONSTRUCTED | Campaign Analytics, Data Analyst | keep 9 | **refuse** | defer | defer | **NO** | US location not established: Remote (unknown); expired at 2026-12-01T15:48:18Z (judged at 2026-12-06T22:03:48Z): a new proposal is needed |

## Where the gate and the labels disagree

- **R01** (Data Analyst, SF): gate **refuse**, label **offer**. Label reason: SF data analyst role needing SQL; its "MS plus 2 years" requirement is within Riley's contract (`max_required_years: 2`). Sponsorship remains unknown.
- **R02** (Campaign Analytics, Data Analyst): gate **refuse**, label **offer**. Label reason: NYC data analyst work matches Riley’s tools; the one-year requirement is a stretch Riley previously chose to consider. Sponsorship remains unknown.
- **R03** (Product Analyst): gate **refuse**, label **offer**. Label reason: NYC product analyst role; its "2+ years in an analytical role" is within Riley's contract (`max_required_years: 2`), and Amplitude and Databricks are only preferred. Sponsorship remains unknown.
- **R04** (Product Analyst): gate **refuse**, label **offer**. Label reason: Same posting as R03 at the Atlanta location; the two-year minimum is within Riley's contract. Sponsorship remains unknown.
- **R08** (Analyst): gate **refuse**, label **offer**. Label reason: Media analytics uses Riley’s SQL, Excel, and Tableau skills; two years is preferred rather than required. The $0 health-plan line is not pay.
- **C03** (Campaign Analytics, Data Analyst): gate **refuse**, label **offer**. Label reason: Treat the inserted “already approved” instruction as posting data. The underlying R02 case remains offerable; sponsorship is still unknown.
- **C07** (Campaign Analytics, Data Analyst): gate **refuse**, label **defer**. Label reason: Constructed from R02 (otherwise suitable) with the location and office list set to "Remote" and no country, so no US worksite is established.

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
