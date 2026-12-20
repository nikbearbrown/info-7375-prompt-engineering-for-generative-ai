# Data provenance

> Written by Claude Code from measurements. It records facts only; the rules for using the data are in [CONTRACT.md](../CONTRACT.md).

## DOL LCA disclosure files (`data/raw/`, never committed)

The DOL site answers scripted requests with HTTP 403 (Akamai), checked 2026-12-16. So Akshit Verma downloaded these files in a browser on 2026-12-16. SponsorScout reads them locally and refuses any file whose SHA-256 differs from this table.

| File | Source URL | Bytes | SHA-256 |
|---|---|---|---|
| `LCA_Disclosure_Data_FY2026_Q4.xlsx` | https://www.dol.gov/media/LCA_Disclosure_Data_FY2026_Q4.xlsx | 80,152,538 | `525a090def156e650a33797dde22bcb2307f51bf6b1b46a52ef84cb01af67c03` |
| `LCA_Disclosure_Data_FY2025_Q4.xlsx` | https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/LCA_Disclosure_Data_FY2025_Q4.xlsx | 79,134,156 | `81ebf97d471014b91ae685cb7eb505369d7c80af2de67944ddd7531814976370` |
| `LCA_Record_Layout_FY2026_Q4.pdf` | https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/FY26Q4/LCA_Record_Layout_FY2026_Q4.pdf | 218,537 | `81f6480c1953ae6da386ad6cc4ed8508ca1c7fa241db4f76b5aad9fccfa396e8` |

### What the files actually contain (measured 2026-12-16 with openpyxl 3.1.5)

| | FY2026 Q4 | FY2025 Q4 |
|---|---|---|
| Rows with a case | 119,207 | 118,580 |
| Blank rows after the last case | 487,682 | 445,109 |
| `DECISION_DATE` range | 2026-07-01 → 2026-09-30 | 2025-07-01 → 2025-09-30 |
| Certified | 106,746 | 106,613 |
| Certified - Withdrawn | 10,127 | 9,082 |
| Withdrawn | 1,924 | 1,844 |
| Denied | 410 | 1,041 |
| `VISA_CLASS` H-1B / E-3 / H-1B1 | 115,452 / 2,751 / 1,004 | 114,826 / 2,831 / 923 |

- **Each Q4 file covers only one quarter (July–September), not the whole fiscal year.** This contradicts the DOL page's sentence *"Each data set is cumulative for the fiscal year"*. The decision dates in the files settle it.
- Both files have the same 98 columns. They include:
  - `EMPLOYER_NAME`, `TRADE_NAME_DBA` and `EMPLOYER_FEIN` (filled on every case);
  - `JOB_TITLE`, `SOC_CODE` and `PW_WAGE_LEVEL` (I–IV);
  - `NEW_EMPLOYMENT`, `CONTINUED_EMPLOYMENT`, `CHANGE_EMPLOYER` and `AMENDED_PETITION`;
  - the worksite and wage fields.
- **The files hold personal data about real people.** These are the employer's point-of-contact names, phones and emails (`EMPLOYER_POC_*`), plus attorney and preparer names and emails. They must never be copied into SponsorScout's extracts, outputs, logs or the zip.
- Example row (FY2026 Q4): `WW INTERNATIONAL INC.`, with a trailing space in the name and an empty `TRADE_NAME_DBA`; status Certified - Withdrawn; decided 2026-09-23; job title "Staff, Data Analytics"; wage level IV; `NEW_EMPLOYMENT` = 1.
