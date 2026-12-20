# Decision recommendation

*Claude's recommendation, 2026-12-08. Nothing here approves, ships or signs anything.*

## The author's decision: **NARROW** (2026-12-08)

The author said they had reviewed Claude's Phase A–J completion report, and decided: *the agent may perform offline evaluation and produce local recommendations, but it must not accept unverified production approval files as proof of the author's authorization.* This is recorded as the author's decision (APPROVAL.md 13, D4). It is not a record that the author reviewed the code, tests or findings. Claude applied it in 71af384 (tests) and cdb8c2f (fixes): R1 fails closed (rule 16), R9 negation handling, R10 preserved uncertainty.

## The author's policy decisions (2026-12-08, D5)

These are recorded as the author's decisions; they are not a record of what the author has reviewed.

1. **R1.** Rule 16 stays enabled. Production approvals remain blocked until human-authenticity verification exists. There is no workaround and no simulated authorization.
2. **R9.** A generic work-authorization requirement is not, by itself, evidence that an F-1 OPT candidate is ineligible. Explicitly incompatible requirements are rejected; uncertain eligibility stays unverified and needs human review. Applied as APPROVAL.md C25 (commits 86cb7f1 tests, 1eab2b4 fix).
3. **R10.** No further Greenhouse requests now. The missing descriptions and their consequences stay documented as limitations.
4. **NARROW is kept**, and SIGN_OFF stays WITHHELD pending the author's review.

## The author's final decisions (2026-12-13)

- **Final academic sign-off: WITHHELD for production authorization**, by Sreevarshan Sathiyamurthy on 2026-12-13.
  - Permitted scope: NARROW, meaning offline analysis, recommendations and clearly labelled synthetic demonstrations.
  - Not permitted: production approvals, applying, emailing, messaging, logging in, or any autonomous consequential action.
- **Findings R1–R16 classified:** 13 GENUINE, 3 PARTIALLY GENUINE (R5, R7, R14), 0 FALSE POSITIVE. The classification is based on the summaries and supporting reports ([AUTHOR_REVIEW_DECISIONS.md](AUTHOR_REVIEW_DECISIONS.md)).
- **Transfer reflection:** the author's five answers ([packet/transfer-reflection.md](packet/transfer-reflection.md)). The task to delegate is repetitive technical verification. The task to keep practising is examining recommendations against their original evidence.

## Claude's recommendation (unchanged): **Narrow**

Ship JS5 as an **offline gate with a supervised-run mechanism proven only in test mode**. Do not use it to act on real postings until the gaps below are closed or explicitly accepted by the author.

## Why

| Evidence | Points to |
|---|---|
| The gate behaves as specified on every case Claude wrote: 22/22 posting cases, 10/10 mechanism cases, strict skip rate 77.3% on the evaluation set; the independent recount agrees (`output/eval/`) | the mechanism works as specified |
| Two real offline runs (2026-12-07T21:01:37Z, 2026-12-08T00:00:46Z) proposed nothing and deferred correctly on stale evidence (`output/runs/`) | it fails safe on real data |
| The controlled failure matched all 7 predictions committed beforehand ([CONTROLLED_FAILURE.md](CONTROLLED_FAILURE.md)) | changed proposals are refused |
| The critical review found 15 issues; 12 are fixed with regression tests ([packet/audit-note.md](packet/audit-note.md#fix-status)) | the code improved under review, but the review was Claude's own |
| **R1:** a hand-written record file was accepted as a production approval. Since D4 every production record fails closed (rule 16); the fabricated-record demonstration was refused, with nothing written | the code still cannot establish human authorship, so there is no real authorization path; this alone rules out **Ship** |
| The valid real path has never run: no fresh evidence, no real proposal, no real approval | nothing supports acting on real postings yet |
| Greenhouse postings are never text-screened for sponsorship or clearance (R10); recorded as unavailable, always flagged (C24) | every postable posting carries only *unverified* flags |

**Why not the other options.**

- **Ship** is ruled out by R1 and by the unexercised real path.
- **Stop** is not warranted: the failure behaviour was observed working, and nothing harmful can happen offline.
- **Defer** would also be defensible, since the real run is blocked on G2. Claude prefers **Narrow**, because the offline parts can be used and assessed now, with a clearly bounded scope.

## Not verified

- **Real postings.** No posting is known to be open today, and none is known to suit the candidate.
- **The expected outcomes.** They are Claude's own and were not checked by a person against job pages.
- **The refresh module.** It has never made a request. The refreshed path was shown only with a synthetic refreshed file.
- **The specification.** APPROVAL.md v0.3–v0.7 have not been reviewed by the author.
- **The chapter text.** The register and the packet were not compared with Chapter 14/15.

## Allowed operations under Narrow

- Running the tests and the offline commands in [README.md](README.md): verify, evaluate, `offline_run` on bundled data, demos, controlled-failure replay, evidence graph, links, ZIP.
- Reading and reviewing every output.
- Creating or removing `PAUSE`.

## Forbidden under Narrow (until the author decides otherwise)

- `python3 -m js5.refresh_liveness --live`, without the author's explicit yes (G2).
- Treating any production approval file as authorization. Rule 16 enforces this: a production record is refused, whoever wrote it. Lifting it needs a verifiable authorship mechanism and a new decision by the author.
- Presenting the TEST or SEEDED supervised demonstrations as a real human authorization.
- Any action other than the local shortlist: applying, emailing, messaging, logging in, submitting (never allowed).
- Pushing to GitHub or submitting to Canvas without the author (G5).

## One task to delegate

Re-running the full offline check list on each change: tests, `--verify`, evaluation and independent recount, controlled-failure replay, evidence graph, links, and the isolated ZIP run. It is mechanical, fully scripted and covered by tests, so an agent can do it and report.

## One task to keep practising

Checking gate decisions against the raw postings by hand. For example, take the 18 `location_mismatch` and 14 `senior_role` skips in `output/runs/20261208T000046Z/gate_records.jsonl`, compare each with its raw record in `inputs/js2_raw/`, and decide yourself whether the skip is right. That judgment is what the expected outcomes lack (gap account item 3).
