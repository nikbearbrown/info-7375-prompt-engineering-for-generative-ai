# Tool evidence matrix (Chapter 11)

All runs 2026-12-09 UTC. Day 2 = `out/runs/20261209T032317Z-day2-live`. Claude replies are real,
saved raw with start times in `W*/claims.jsonl`.

## 1. Every claim the agent makes that I would rely on

| claim about a posting | produced by | check that supports it | failure the check catches | why it fails differently from the producer | result on day 2 |
|---|---|---|---|---|---|
| **still live** (Greenhouse) | presence in this run's board list (S1) | `GET /v1/boards/<b>/jobs/<id>` on the API host: live only if HTTP 200 **and** the body's `id` is this job; 404 = gone; anything else = unknown | a stale list, a remembered posting that has closed, a 200 for some other page | a second endpoint queried per job, not the list; but the **same company's ATS**, so an ATS-wide error fools both | 33 checked: 31 live, 2 gone |
| **still live** (Ashby) | presence in the board list | presence in this run's complete list | only a missing posting | **does not fail differently**: same endpoint as discovery. I state it as unchecked-by-independent-means | 60: 52 live, 8 gone |
| **still live** (remembered) | memory: "live when last observed" | the per-job GET above, today | memory that is fresh but no longer true | memory is an old observation; the GET is a new one at the source | **2 of 2 remembered-live postings were gone (HTTP 404)** — MEMORY.md §4 |
| **new** | memory diff: uid absent from the previous state | only counted "new" if that board had an earlier **complete** fetch; else `unknown` | everything looking new after a failed or truncated fetch | depends on fetch completeness (sha, `meta.total`, drop rule), not on the diff that made the claim | 245 added day 1 → day 2 |
| **location** | Claude's reading of the text | words shared with the API's structured `location` field | a misread or invented city | the ATS field is entered by the employer, separately from the prose Claude read | 10 claims, all supported |
| **remote / hybrid / on-site** | Claude's reading | Ashby: `workplaceType` field (after C9); Greenhouse: quote found verbatim and names an arrangement | invented arrangement, invented quote | a field / a character-level lookup, not a reading. **But see §3: the first field I chose was wrong** | after re-check: 9 supported, 1 insufficient |
| **work authorization / sponsorship** | Claude's reading | quote found verbatim + contains a sponsorship term + negation polarity matches the claim; "not stated" is contradicted if the text contains any sponsorship term | invented quote, flipped polarity ("unable to sponsor" read as "sponsors"), a missed statement | string search in the source, not a model's interpretation. Does **not** catch a correct quote whose meaning is subtler than the term list | 10 claims, all supported (re-check) |
| **pay** | Claude's reading | every dollar amount in the claim appears among the source's dollar amounts (`$150K` = `$150,000`); "not stated" is contradicted if the source has a dollar amount | invented, transposed or rounded numbers | numeric lookup in the source text | 8 supported, 2 insufficient (GBP and multi-currency: the check reads `$` only) |
| **any number in the run summary** | code (REPORT.md) and Claude (`claude_summary.json`) | `js4/trace_check.py`: recompute every metric from the files on disk; posting counts from the raw bytes with plain `json`, not the watcher's parser | "42 in the trace, 99 in the claim" | recomputation from saved files, not the counters the report was written from. Same run, same machine: a bug that corrupts the files themselves fools both | code report 29/29; Claude summary 20/20 |

Which of these counts as **independent** is Saloni's decision (SIGNOFF.md, driver's seat). My
proposal: the per-job GET, the structured fields and the numeric/quote lookups count; the Ashby
liveness check and the trace check's agreement on files the same run wrote do not fully count.

## 2. Checks that ran, with output

| check | ran on | output file | result |
|---|---|---|---|
| per-job liveness GET | 33 Greenhouse postings, day 2 | `out/runs/*day2-live/W1/liveness.jsonl` | 31 live, 2 gone (both remembered from 2026-11-26), 0 unknown |
| list-presence liveness | 60 Ashby postings, day 2 | `.../W2/liveness.jsonl` | 52 live, 8 gone |
| claim checks (S7) | 9 parsed Claude replies, 36 claims | `.../W*/verified.jsonl` | 26 supported, 4 contradicted, 6 insufficient (as run) |
| claim checks after C9–C11 | the same saved replies + the 1 that did not parse | `.../W*/verified-recheck.jsonl`, `recheck_summary.json` | 36 + 4 claims: 37 supported, 0 contradicted, 3 insufficient |
| trace check, code report | 29 numbers | `.../trace_check.json` | 29 ok |
| trace check, Claude's summary | 20 numbers Claude listed | `.../trace_check_claude_summary.json` | 20 ok, 0 mismatch |
| **PLANTED report error** | real report with `W2.kept` changed 52 → 99 | `out/planted/20261209T032317Z-day2-live-planted.json` | **caught**: 1 MISMATCH (trace 52, claim 99), 28 ok |
| **PLANTED claim error** | real supported pay claim "$500,000 — $850,000 USD" changed to "$99,000— $850,000 USD" | same file | **caught**: contradicted, "claimed [99000] not among source amounts [500000, 850000]" |
| completeness | truncated lists (simulated) | `out/runs/*premortem-truncated-*/W*/boards.json` | Greenhouse caught by `meta.total`; Ashby caught by the 50% drop rule |

Both planted errors were made by `scripts/plant_error.py` from real outputs. The planted values are
marked `PLANTED` in the file; the run's own files were not changed.

## 3. A check that failed differently — and was wrong (later finding C9)

My first remote check for Ashby used the API's `isRemote` boolean, chosen because it is a
structured field that a model's reading cannot influence. On day 2 it labelled 4 of Claude's
remote claims **contradicted**. Reading three of the postings showed `isRemote: true` together with
`workplaceType: "Hybrid"` and the text "We use a hybrid work model of 3 days in the office per
week". Claude was right and the "independent" check was wrong. Failing differently is necessary
for a check to be useful; it does not make the check correct. The check now uses `workplaceType`
(PLAN.md §9, C9), and the original labels are kept beside the re-check.

The fourth case is subtler: Claude said "not stated" for a Tokyo posting whose text never mentions
the arrangement, while `workplaceType` says Hybrid. Claude was not shown that field. The re-check
labels it **insufficient** (true of the text, incomplete about the job), not contradicted.

## 4. What the checks do not catch

- A quote that is real but sits next to injected text: in the injection test (PREMORTEM.md §4)
  Claude quoted "We are unable to sponsor visas for this role", which came after the injection.
  The flagged-span rule only rejects quotes that are themselves instruction-like.
- Pay in other currencies (GBP, EUR, CAD): `insufficient`, not checked.
- An employer's own field being wrong (as `isRemote` was): only a second source or a person catches it.
- A correct quote with a misread meaning beyond negation (e.g. "sponsorship considered case by case").
