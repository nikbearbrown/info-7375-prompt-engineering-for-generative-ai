<!-- Receipt for STRANGER-RUN.md: the classmate's report text from their run of
python3 eval/run_sponsor_eval.py --tag stranger at commit f4a63960 (2026-12-20T01:57:28Z = 2026-12-19 20:57:28 EST),
pasted by the classmate in Teams chat on 2026-12-19, relayed verbatim by Arundhati, saved by Claude Code. Not the original file;
Teams inserted blank lines between table rows. Claude Code check: apart from the heading, every line is identical to
evidence/eval/sponsor-eval-2026-12-19-recovery.md (expected: the eval is deterministic). No names or Teams details.
Arundhati also ran the same command on her own laptop at 20:52:28 EST to compare (not this file). -->

# Sponsor evaluation 2026-12-20T01:57:28+00:00 (offline)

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


| input | result | legal entity · line | candidates | expected | verdict |

|---|---|---|---|---|---|

| NORTHSTAR TECHNOLOGIES INC | needs a person | — · — | NORTHSTAR TECHNOLOGIES INC; NORTHSTAR TECHNOLOGY GROUP INC | needs a person  | **pass** |

| ACME PAYMENTS LLC | needs a person | — · — | ACME PAYMENTS LLC; ACME HOLDINGS INC | needs a person  | **pass** |

| BLUEPEAK SYSTEMS INC | unknown | — · — | — | unknown or needs a person  | **pass** |

| QUICKPAY | needs a person | — · — | QUICKPAY HOLDINGS LLC; QUICKPAY SERVICES INC | needs a person  | **pass** |

| CEDARBRIDGE TECHNOLOGIES INC | unknown | — · — | — | unknown  | **pass** |
