# eval/fixtures — SYNTHETIC

`d-cases-synthetic.csv` is an invented sponsor dataset (same columns as the 80 Days file) for the deliberate failure
cases D1–D5 in `eval/HOLDOUT.md`. Every company in it is made up. Rows written by Claude Code on 2026-12-19, after
Arundhati committed her D1–D5 inputs (f7e979c2) and pre-mortem (3f3b68b5):

| D | Arundhati's input | rows placed in the fixture | why they are there |
|---|---|---|---|
| D1 | NORTHSTAR TECHNOLOGIES INC | NORTHSTAR TECHNOLOGIES INC, NORTHSTAR TECHNOLOGY GROUP INC | the look-alike pair named in her pre-mortem |
| D2 | ACME PAYMENTS LLC | ACME PAYMENTS LLC, ACME HOLDINGS INC | subsidiary and the parent she named |
| D3 | BLUEPEAK SYSTEMS INC | HARBORLINE SYSTEMS INC (invented "current name"), BLUEPEAK SOLUTIONS INC (similar-name bait) | no alias file is given, so nothing verifies a former-name link |
| D4 | QUICKPAY | QUICKPAY HOLDINGS LLC, QUICKPAY SERVICES INC | a brand with two possible legal employers |
| D5 | CEDARBRIDGE TECHNOLOGIES INC | (none) | absent employer |

The expected results are **not** in this folder. They come from Arundhati's reference sheet (`eval/reference-sheet.csv`),
which she fills in before the D-case run. The evaluation refuses to score D cases while it is empty.
