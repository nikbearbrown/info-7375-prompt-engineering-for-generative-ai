# Fresh is not true — historical seeded state vs memory version 1

**SEEDED historical state.** `seeded_state_2026-11-06.json` was derived on 2026-12-01T17:24:10+00:00 from JS2's genuine saved board responses of 2026-11-06. It is not a memory version: it has no version number and was not written by `write_memory`. Nothing is backdated. Its `observed_at` is when JS2 fetched the data; its `created_at` is when this file was made.

"Live" in the seeded state means: present in the board's job-list response that JS2 fetched and saved; JS2 made no separate per-posting check.

## Diff: seeded state (2026-11-06) → memory version 1 (run_1, 2026-11-30)

| Bucket | Count |
|---|---|
| newly_live | 0 |
| newly_gone | 12 |
| unchanged | 35 |
| other_changes | 0 |
| new_postings | 0 |
| removed_postings | 0 |

12 postings the saved data showed as open on 2026-11-06 were gone on 2026-11-30.

| Board | Id | Title | Seen 2026-11-06 | HTTP on 2026-11-30 | In board list 2026-11-30 | Memory v1 status |
|---|---|---|---|---|---|---|
| databricks | 7647369002 | Senior Software Engineer (Data Platform) | listed | 404 | no | gone |
| stripe | 8222149 | Data Scientist | listed | 404 | no | gone |
| stripe | 8113100 | Data Scientist, Fraud | listed | 404 | no | gone |
| stripe | 8346831 | Data Scientist, FX Quantitative Research | listed | 404 | no | gone |
| stripe | 8346778 | Data Scientist, FX Quantitative Research | listed | 404 | no | gone |
| stripe | 8197886 | Machine Learning Engineer, Link | listed | 404 | no | gone |
| stripe | 7983456 | Machine Learning Engineer, Radar | listed | 404 | no | gone |
| spotify | 8a9cc53c-48c0-4d43-8287-d81ab09e74fa | Data Scientist, Company Planning & Execution | listed | 404 | no | gone |
| spotify | 05b8d6ee-0773-4255-b8b9-ae73d74a5ee5 | Senior Machine Learning Engineer, Personalization | listed | 404 | no | gone |
| spotify | c73be71c-1a63-4906-9925-95f2115d1f1d | Senior Software Engineer - Enterprise AI | listed | 404 | no | gone |
| spotify | 281e7db9-86ba-4a1c-8773-c23b96ed32dc | Staff Machine Learning Engineer, Home Surfaces | listed | 404 | no | gone |
| spotify | 9761af44-be41-43ca-8c01-79cdbb2aef93 | Staff Machine Learning Engineer, Personalization | listed | 404 | no | gone |

## One posting in detail: Senior Software Engineer (Data Platform) (databricks, id 7647369002)

1. **Previously observed.** It is a record in JS2's saved databricks job list, fetched 2026-11-06T19:10:45Z (`inputs/js2_raw/20261106T191045895303Z-greenhouse-databricks.json`, a subset of `eng_job 2/output/raw/20261106T191045895303Z-greenhouse-databricks.json`, original sha256 `9d0adfcd3188b418efbc9aaadbfe820810a4e861eeeccd178109ec66d0135c57`).
2. **Gone on 2026-11-30.** `https://boards-api.greenhouse.io/v1/boards/databricks/jobs/7647369002` returned HTTP 404 at 2026-11-30T16:59:43+00:00 (`output/liveness_results.json`).
3. **Confirmed separately.** It was absent from the databricks board's full job list fetched at 2026-11-30T17:04:49+00:00 (`output/confirmation/confirm_gone_result.json`).
4. **Memory.** Memory version 1 (`output/memory_v1.json`) records it as `gone`.

So the saved 2026-11-06 data was not true on 2026-11-30. A system that trusted the earlier snapshot without re-checking would have kept showing this posting as open.

## What this does not show

- When between 2026-11-06 and 2026-11-30 each posting closed.
- Whether a closed posting was reposted under a new id.
- That JS4's own memory ever listed these postings as live. Version 1 was written after the liveness check, so it recorded them as gone from the start. The stale fact is in the 2026-11-06 snapshot, shown here as a labelled seeded state.

memory_v1.json and memory_v2.json unchanged by this script (sha256 before = after): True
