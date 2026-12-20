# Corrected recovery fixture (SEEDED)

This folder is the corrected SEEDED fixture for the controlled-failure recovery
(packet/PLAN.md section 7.10; failure case 1 in evaluation/SELECTION-RULE.md
section 5). It was written by Claude Code (Opus 5.5) on 2026-12-17 at the
owner's decision (recovery option b). Everything here is SEEDED, synthetic test
data: no real DOL filings, no ai-jobs rows and no reference labels. The
responses are hand-written FIXTURE responses, marked
`"provenance": "FIXTURE — not Claude output"`; they are not Claude output.

It is used for run RECOVERY-1 with the frozen implementation
(evaluation/IMPLEMENTATION-FREEZE.md); no code was changed. The original SEEDED
fixture in `fixtures/synthetic/` is unchanged, including the deliberate wrong
Northstar answer used in FAILCASES-1.

## Inputs

The frozen loop numbers inputs by row, so the two Northstar inputs are
renumbered here:

| Here | In fixtures/synthetic (FAILCASES-1) | Input employer | Posting title |
|---|---|---|---|
| 001 | 002 | Northstar Analytics Inc. | Data Analyst |
| 002 | 003 | Northstar Analytics Group LLC | Marketing Data Analyst |

## Files

| File | What it is |
|---|---|
| `inputs.csv` | the two Northstar rows copied unchanged from `fixtures/synthetic/inputs.csv` (their URLs still end in 002 and 003) |
| `slim_synthetic.csv` | the header and the 5 Northstar rows copied unchanged from `fixtures/synthetic/slim_synthetic.csv` |
| `responses/001-1.json` | corrected FIXTURE answer: Northstar Analytics Inc. cites its own filings SYN-NSI-0003, SYN-NSI-0002 and SYN-NSI-0001 |
| `responses/002-1.json` | the unchanged FIXTURE answer for Northstar Analytics Group LLC (SYN-NSG-0001, SYN-NSG-0002), as in `fixtures/synthetic/responses/003-1.json` |
| `responses/MANIFEST.json` | SHA-256 of the two responses |
| `seeded_expectations.json` | SEEDED expected entities: 001 NORTHSTAR ANALYTICS INC, 002 NORTHSTAR ANALYTICS GROUP LLC |
| `manifest.json` | SHA-256 of the files above |

Expected result (tests/test_recovery_fixture.py): both inputs pass the
independent check, no conflicts, no blocked results and no referrals.
