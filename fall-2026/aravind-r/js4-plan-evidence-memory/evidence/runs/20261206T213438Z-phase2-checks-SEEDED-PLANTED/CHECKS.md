# Phase 2 check run, 20261206T213438Z

Offline: no request sent, no claude call. Source = SEEDED raw responses of 2026-11-10 (data/seed/, sha256 verified against SEED-MANIFEST.json).

## 1. quote-grounding on 7 real JS3 Claude replies

33 quotes from 6 replies (model as shown in claude.ai: Claude Opus 5.5 (as shown in the claude.ai model selector); obtained 2026-11-25). Found verbatim in the raw source by the JS4 checker: **33 of 33**.

- NOT CHECKED: A014.json (gh-airbnb:8303742): board gh-airbnb is not in the JS4 seed (only gh-stripe and lv-spotify were copied); not checked
- 14 claims carried no quote (kinds: judgment); there is nothing to ground, so they are not counted.

## 2. Claims about real SEEDED postings (CONSTRUCTED / PLANTED / FALSE-FRIEND)

| id | label | type | expected | verdict | check | detail |
|---|---|---|---|---|---|---|
| S1 | CONSTRUCTED | sponsorship | supported | **supported** | quote-grounding | verbatim span found in the source |
| S2 | PLANTED paraphrase | sponsorship | unsupported | **unsupported** | quote-grounding | quote is not a verbatim span of the source posting: "This role requires candidates to have the right to work in Singapore." |
| S3 | FALSE-FRIEND (verbatim, has the word 'sponsor', not about work authorization) | sponsorship | supported | **supported** | quote-grounding | verbatim span found in the source |
| P1 | CONSTRUCTED | pay | supported | **supported** | pay | every claimed number is in the source [87069,124385] |
| P2 | PLANTED wrong number | pay | contradicted | **contradicted** | pay | claimed [87069,142385], source has [87069,124385]; not in source: 142385 |
| P3 | PLANTED false friend ($20M-$50M is payment volume, not pay) | pay | unsupported | **unsupported** | pay | no pay figure in the source posting |
| P4 | CONSTRUCTED | pay | supported | **supported** | pay | every claimed number is in the source [121600,182400] |
| L1 | CONSTRUCTED | location | supported | **supported** | location-structured | claimed "Singapore"; structured ["Singapore"] |
| R1 | PLANTED (workplaceType is onsite) | remote | contradicted | **contradicted** | remote-structured | claimed remote=true; structured workplaceType=onsite |
| L2 | PLANTED (structured location is South San Francisco) | location | contradicted | **contradicted** | location-structured | claimed "San Francisco"; structured ["South San Francisco"] |

E_verdicts on these verdicts: pass. As expected: 10 of 10.

## 3. summary-vs-trace on the PLANTED fixture

Fixture test/fixtures/PLANTED-summary-99-vs-trace-42: the trace lists 42 postings; the summary claims 99.

Result: ok = false; mismatches = [{"field":"counts.listed","trace":42,"summary":99}]

## Not run here

Liveness needs live requests to the single-posting endpoints. Per PLAN.md, no live request is sent before preflight prints runnable: YES, so the liveness check runs in the Phase 3 live run.
