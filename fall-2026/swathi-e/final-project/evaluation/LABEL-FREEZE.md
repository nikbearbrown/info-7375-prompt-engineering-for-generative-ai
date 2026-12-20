# Label Freeze

Sanitized copy of the private LABEL-FREEZE.md (sha256 17d9e8cd928717923e0dc53b66720f4b0ddfd92024ba8a44de2c62a4f727fbee); validation folder names and employer-specific details removed.

Date: December 16, 2026

## Approval

Swathi Baba Eswarappa explicitly approved the final label freeze on December 16, 2026, in a Claude Code session. The approval message carried no timestamp; this record was created immediately afterwards, at 2026-12-16 18:45 EST (-0500), after the pre-freeze checks below passed.

## Frozen files

| File | SHA-256 |
|---|---|
| LABELS.csv | `4699e2e441698176b0cefd8fd18c045f82bb58bbc718437f9526fe566b91be6c` |
| LABELLING-GUIDE.md | `975099f0cafe565796d333bcf6ed62392d09f7f53f52e1c493423ee42bde1c6c` |
| LABELLING-DECISIONS.md | `3ebd8af544d779b85a291a2fb3ad0e7556c819318fbffb57c5ba31ddc37006e1` |

Frozen selection files (stored in `~/INFO7375/data/final-project/selection/`, unchanged and recorded in `evaluation/SPLIT-FREEZE.md`):

| File | Employers | SHA-256 |
|---|---:|---|
| dev.csv | 20 | `1efc49ace3fbcf0aba9c2264038ea22c1aa69ffb7c9bda90ed56c6a6f2fcf511` |
| heldout.csv | 40 | `3350a6acebaa63d900fc1fb94d2a0f45b9e9433106d15e3f3bd8775068d60d1b` |

The two selections are disjoint and together equal the 60 employers and posting titles in LABELS.csv. Membership is not recorded here.

## Final label distribution

| Label | Employers |
|---|---:|
| match | 35 |
| no match | 15 |
| ambiguous | 10 |
| blank | 0 |
| Total | 60 |

## Validation evidence

Stored read-only outside the repository, each run with its own SHA256SUMS manifest. Folder names and employer-specific details are kept private.

- v1 (initial pre-freeze validation): 59 PASS, 2 FAIL, 1 INFO. The two failures were documentation gaps in two label records; both were corrected with the labeller's approval.
- v2 (after those two corrections): 62 PASS.
- v3 (after one further label revision approved by the labeller): 66 PASS, 0 FAIL, 3 NOT CHECKED on the frozen LABELS.csv. A fresh run immediately before the freeze produced byte-identical output.

## Limitations (NOT CHECKED)

1. Consistent treatment of comparable cases is a human occupational judgment; it was reviewed manually and cannot be decided mechanically.
2. Human observations of original postings (availability, duties, live titles) were not independently verified; they are recorded as the labeller's own observations.
3. Occupational relevance conclusions are human judgments; the slim DOL dataset contains no job descriptions.

## Commitments

- The labels were frozen before any matcher predictions or held-out results were viewed. The matcher has not been run.
- The reference labels will not be changed to improve future evaluation scores.
