# Split freeze

**Date:** Dec 15, 2026

## Input

- ai-jobs commit: `5c51503a`
- Path: `data/jobs/2026-10-24/entry-level.csv`
- Input SHA-256: `ecfac10884e7920698f7811fcea85f40428ac71097fe286f26d209f6fee04a36`

## Run

- Script: `select_employers.py`, run with no exclusions file
- Seeds: 42 (company order and posting choice), 43 (dev/held-out split)
- Python: `Python 3.12.2`
- US companies with company and title: 127

| Group | Selected | Dev | Held-out |
|---|---:|---:|---:|
| 1 | 24 | 8 | 16 |
| 2-5 | 18 | 6 | 12 |
| 6-20 | 13 | 4 | 9 |
| >20 | 5 | 2 | 3 |
| Total | 60 | 20 | 40 |

## Outputs

- `dev.csv` SHA-256: `1efc49ace3fbcf0aba9c2264038ea22c1aa69ffb7c9bda90ed56c6a6f2fcf511`
- `heldout.csv` SHA-256: `3350a6acebaa63d900fc1fb94d2a0f45b9e9433106d15e3f3bd8775068d60d1b`
- Both files are stored outside the repository at `~/INFO7375/data/final-project/selection/` and are not committed (ai-jobs license pending).
- Two runs gave identical SHA-256 values for both files.

## Exclusions

Exclusion review (Swathi): I opened the posting links for Sierra and Schonfeld on Dec 15, 2026. Both were open job postings on the companies' own job boards (Ashby and Greenhouse), so both are company names, not people. No exclusions were needed.
