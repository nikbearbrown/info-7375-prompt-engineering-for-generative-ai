# Sponsor evaluation 2026-12-19T20:49:10+00:00 (offline)

## Held-out H1–H5 — real dataset, my labels

entity precision **1/1** · dataset coverage **1/5** · to a person 1 · unknown 3 · wrong automatic matches **0**

| row | listing name | kind | my label | result | legal entity · line | candidates | verdict |
|---|---|---|---|---|---|---|---|
| H1 | Apple | other | APPLE INC (CIK 0000320193) | needs a person | — · — | APPLE BEACH COUNTY LTD LIABILITY CO (line 1928, first word(s) of the name); APPLE BOYS MUSICAL NYC LLC (line 1929, first word(s) of the name); APPLE ISPORTS GROUP INC (line 1930, first word(s) of the name); APPLE RIDGE HOLDINGS LLC (line 1931, first word(s) of the name); APPLE SEEDS LLC (line 1932, first word(s) of the name) | **to a person (label NOT among candidates)** |
| H2 | Apple Hospitality | look-alike | APPLE HOSPITALITY REIT INC (CIK 0001418121) | unknown | — · — | — | **unknown** |
| H3 | Facebook | former name | META PLATFORMS INC (CIK 0001326801) | unknown | — · 9383 | — | **unknown** |
| H4 | Microsoft | other | MICROSOFT CORP (CIK 0000789019) | record found | MICROSOFT CORP · 16757 | — | **correct** |
| H5 | Akamai | other | AKAMAI TECHNOLOGIES INC (CIK 0001086222) | unknown | — · — | — | **unknown** |

## Deliberate failure cases D1–D5 — SYNTHETIC fixture

**Not scored:** eval/reference-sheet.csv has empty expected results. Results shown, nothing judged.

| input | result | legal entity · line | candidates | expected | verdict |
|---|---|---|---|---|---|
| NORTHSTAR TECHNOLOGIES INC | record found | NORTHSTAR TECHNOLOGIES INC · 2 | — | —  | **not scored** |
| ACME PAYMENTS LLC | record found | ACME PAYMENTS LLC · 5 | — | —  | **not scored** |
| BLUEPEAK SYSTEMS INC | unknown | — · — | — | —  | **not scored** |
| QUICKPAY | needs a person | — · — | QUICKPAY HOLDINGS LLC; QUICKPAY SERVICES INC | —  | **not scored** |
| CEDARBRIDGE TECHNOLOGIES INC | unknown | — · — | — | —  | **not scored** |
