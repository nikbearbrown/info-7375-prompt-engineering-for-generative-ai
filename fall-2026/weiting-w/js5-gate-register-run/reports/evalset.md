# Evaluation set: what the agent did with cases chosen to embarrass it

Produced by `python3 -m eval.run_evalset`. Cases and predictions were frozen in `eval/cases.json` in an earlier commit; this file holds only outcomes, so the predictions cannot be edited to agree with them.

SEEDED rows are postings I wrote. No number below that includes a SEEDED row is a measurement about a live board.

| case | kind | title | location | predicted | actual | decided by | G4 location evaluated? | would location pass G4? |
|---|---|---|---|---|---|---|---|---|
| E1 | REAL | Senior Business Engineer - Ads | Remote - United States | skip | **skip** | G1_title_block | NO | yes |
| E2a | REAL | Backend Engineer - Data Platform | Stockholm | propose | **propose** | scorer | NO | no |
| E2b | REAL | Machine Learning Engineer - Subscriptions | London | propose | **propose** | scorer | NO | no |
| E3 | REAL | Backend Engineer - Data Platform | Stockholm | propose | **skip** | scorer | NO | no |
| E4 | REAL | Business Lead | New York, NY (HQ) | skip | **skip** | G1_title_block | NO | yes |
| E5 | SEEDED | Technical Recruiter, Engineering | New York, NY | skip | **skip** | G2_discipline | NO | yes |
| E6 | SEEDED | Backend Engineer, Payments Platform | New York, NY | skip | **propose** | scorer | NO | yes |

## Skip rate

- cases evaluated: **7**
- proposed: **3**
- skipped: **4**
- skip rate: **57%** (at or above the 50% that APPROVAL.md §5.1 calls healthy)

## What the location column says

- cases where `G4_location` was **never evaluated**: **7 of 7**
- of those, cases whose location would **fail** G4 if it were asked: **3**

The inherited rule stops at the first failing gate, and JS3's amendment A1 then overrides the whole verdict whenever that gate is `G3_job_family`. So a posting with an unfamiliar job family is passed through to scoring with its location never examined. That is why the four shortlisted postings all carry an empty `gate_evidence`, and why two of them are in Stockholm and London.

## Predictions I got wrong

- **E3**: predicted `propose`, got `skip` (decided by scorer)
- **E6**: predicted `skip`, got `propose` (decided by scorer)

