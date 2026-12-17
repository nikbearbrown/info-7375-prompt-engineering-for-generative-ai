# Synthetic fixtures (SEEDED)

Every file in this folder is SEEDED, synthetic test data written by Claude Code
(Opus 5.5) on 2026-12-17 for the milestone-1 tests (packet/PLAN.md section 8).
Nothing here comes from the DOL files, the ai-jobs snapshot, the selection
files or the reference labels. Before the names were chosen, a count-only search
of the real slim file found zero rows for BRIGHTWATER, NORTHSTAR ANALYTICS,
CEDARLINE, QUARRYSTONE, OAKHAVEN, VELLORA, QUILLFEATHER, LUMENFIELD, HARBORVIEW,
MARROWIND and "SYN-". All case numbers start with `SYN-`.

The responses in `responses/` are hand-written FIXTURE responses, marked
`"provenance": "FIXTURE — not Claude output"`. They are not Claude output.

| File | What it is |
|---|---|
| `slim_synthetic.csv` | 78 rows in the slim format: the 16 keep-list columns (DATA-BOUNDARY.md section 2) plus SOURCE_QUARTER |
| `inputs.csv` | 12 inputs with the split-file columns `group, company, title, url` (evaluation/select_employers.py); input ID = 1-based row number, three digits |
| `responses/<input_id>-<attempt>.json` | FIXTURE model responses; `responses/MANIFEST.json` lists their SHA-256 |
| `seeded_expectations.json` | SEEDED expected entities for the Northstar inputs (PLAN.md section 2); not reference labels |
| `manifest.json` | SHA-256 of the files above, in the shape planned for config/manifest.json (section 8.10) |

## Inputs

| ID | Input employer | What it exercises |
|---|---|---|
| 001 | Brightwater Robotics, Inc. | 35 Certified filings: only 30 sent, tie on the cut date; newer Withdrawn, Certified - Withdrawn and Denied filings are counted but never evidence |
| 002 | Northstar Analytics Inc. | Failure case 1 (SEEDED): response cites the Group LLC's filing |
| 003 | Northstar Analytics Group LLC | Correct citation, but the same case was already attributed to 002 (section 8.7) |
| 004 | Cedarline Health | Failure case 2: response cites a Certified - Withdrawn filing as positive evidence |
| 005 | Quarrystone Mobility LLC | Failure case 3: response cites the invented case SYN-9999 |
| 006 | Oakhaven Foods | Failure case 4: occupation mismatch (Food Scientist filings, ML Engineer posting) |
| 007 | Velloran Labs | Failure case 5: no filings; response borrows similar VELLORA LABS INC's filing |
| 008 | Quillfeather | Found only through the DBA name (section 8.2) |
| 009 | Lumenfield | 13 matching entities: 10 sent, ranked by PLAN.md 9.3 (exact name LUMENFIELD first, then total filings, then name); response is ambiguous |
| 010 | Harborview Ledger Co | First response invalid, retry valid |
| 011 | Marrowind Systems | Both responses invalid: ambiguous, invalid_model_response, referred (PLAN.md 9.2) |
| 012 | Brightwater Robotics, Inc. (Payroll Clerk) | "no match" based on truncated evidence (35 Certified, 30 sent): check fails (PLAN.md 9.7) |

Failure cases 1-5 follow evaluation/SELECTION-RULE.md section 5 (PLAN.md section 8.13).
