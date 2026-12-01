# EVIDENCE MATRIX — Job-Search Agent 4 (Chapter 11)

Written by Nishant U on 2026-11-29, before any JS4 code or run; drafted with Claude, approved by me. Applies PLAN.md v2 (commit 890a91a).

Each row is one kind of claim the run can report. "Checked by" must reach the claim by a route that fails differently from "produced by". Where it doesn't, the row says so (LIMIT).

| claim | produced by | checked by | failure it catches | why the check fails differently from the producer | run in JS4? |
|---|---|---|---|---|---|
| **new** | P3 diff code | An independent recount: its own JSON parse of the saved raw bodies against snapshot.json, in separate code | Dropped or duplicated IDs | Different code reads the raw bytes directly instead of P3's diff.json | yes |
| **still live** | Listed on the board | Per-job GET /v1/boards/<board>/jobs/<id> (404/410 = gone) | Memory says live, but the posting is gone | A different endpoint, asked a different question (one job by id, not "what is listed") | yes (Greenhouse only; at most 6 candidates from gone_from_list per run, least recently checked first) |
| **location/remote** | The filter's quote | Exact substring of the normalised location field; for Ashby, also compared with the structured isRemote / workplaceType | A quote from the wrong field; the "hybrid" false friend (Ashby sets isRemote = true for Hybrid; in the saved Nov 10 poshmark response, 8 postings are "US California (Redwood City) - Office" with isRemote = true and workplaceType = Hybrid) | Structured fields vs free text | yes |
| **sponsorship** | Phrase match | Negation window (8 words) plus benefits-word exclusion | "Employer-sponsored retirement plan" counted as visa sponsorship (in the saved Nov 10 faire response, all 68 postings contain it; in instacart, all 10 "sponsor" matches are business senses; 0 postings in the three saved boards state a visa-sponsorship policy) | **LIMIT:** both are word-based and read the same text, so their failures are correlated. A phrasing neither word list anticipates fools both | yes |
| **pay** | Regex on the text | Numbers re-parsed from the quote | A wrong min or max | **LIMIT:** same text source. The stronger check (Greenhouse `pay_transparency=true` on the per-job endpoint, structured `pay_input_ranges`) costs one request per posting, outside PLAN's budget of 10, so it is listed as not run | partly (the re-parse runs; the pay_transparency check does not) |
| **summary numbers** | P9 report | P10 recount from the trace | A planted error ("42 in the trace, 99 in the claim") | It counts the trace and never reads the summary's own numbers | yes, with a PLANTED error, labeled planted in the run record |

## Note: one row is stricter than PLAN.md v2
PLAN.md v2's decision rule for **new** checks the key against snapshot.json and "this run's diff.json listed IDs". diff.json is P3's own output, so that rule is not independent of the producer. This matrix requires the independent recount from the raw bodies instead. PLAN.md is unchanged; reconciling the two needs a dated amendment to PLAN.md by me.

## Shared assumptions that remain even when the checks agree
- **The raw response itself could be stale or wrong.** Every check except the per-job GET reads the same saved body. A matching sha256 proves only that the saved file is the one that was hashed, not that the board was right.
- **Both checks trust the board API.** The per-job endpoint is on the same host and comes from the same vendor as the list. A Greenhouse outage that returns 404s, or a list that lags the per-job state, would fool both.
- **snapshot.json is taken as the truth about memory.** If P1 saved a wrong snapshot, both the P3 diff and the recount compare against the same wrong snapshot.
- **One normalisation function.** P5's quotes and P6's substring check both use the same function (PLAN.md v2). A bug in it (for example, stopping after one round of unescaping) affects producer and checker together.
- **The rules were written by the same person, from the same three boards.** The sponsorship and pay word lists come from the Nov 10 responses; a posting phrased differently is outside both.
- **The per-job check covers absence, not content.** A 200 says the job still exists, not that its location, pay or text are unchanged.

## What disagreement does (per PLAN.md v2)
- A claim whose check disagrees is **unverified** (stored with its reason and rule id) or **contradicted**. It is never re-run or re-asked: **no identical retry**.
- A report number that differs from P6 or the trace: the report is **withheld** (not published) and the run ends **incomplete**. The P8 commit stands.
- A per-job status other than 404/410 never makes a posting gone: 200 → absent_from_list; 3xx, 403, 429 → unconfirmed; 5xx or timeout → one retry if the budget allows, else unconfirmed.
- Only a 5xx or timeout gets a retry, once. A failed verification is not a transient error.
