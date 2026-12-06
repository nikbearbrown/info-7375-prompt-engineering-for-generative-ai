# The tool evidence matrix (Chapter 11)

> Claude Code drafted this file from the run records it cites. The run is `out/runs/20261206T135829Z/` (day 2, live, 2026-12-06). Lines marked **My view** are for my own words.

## Every claim the agent makes about a posting that I would rely on

| Claim | Generator (what produces it) | Check (what tests it) | What failure the check catches | Why the check fails differently from the generator |
|---|---|---|---|---|
| **still live** | today's board list, or memory from an earlier run | S3: a GET to the posting's **own URL** (Greenhouse, Lever). Ashby: none exists (401), so `cannot_check` / `absent_from_list` | a remembered or listed posting that has closed | lists and memory are records of the past; the posting's own URL is asked now |
| **new** | S2 set difference (`agent4/diff.py`) | `scripts/recompute_diff.py`: a second script that **imports nothing from agent4**, parses ids from the raw bytes, and reads the memory version the run used | ids compared by position; a stale memory version; a wrong set | a different program computing from the raw inputs |
| **location / remote** | a fresh Claude session reading the posting text (`prompts/claims_v1.md`) | the board's **structured field**. Ashby: `workplaceType` + `isRemote`, and **if they disagree, `cannot_check`** (review C4). Lever: `workplaceType`. Greenhouse: no field, so `cannot_check` | a model saying "remote" for a hybrid role, or missing what the employer stated | a field the employer set, not a reading of prose |
| **sponsorship / work authorization** | the same Claude reading: `sponsors` / `does_not_sponsor` / `requires_authorization` / `does_not_say`, with a quote | code: (1) the quote is in the raw text **verbatim**; (2) a **fixed keyword + negation rule** over the quoted sentence (review C6); (3) since R1, a `does_not_say` claim **fails** if any sentence mentions sponsor / visa / authorization | an invented statement; a quote that says the opposite; a statement Claude missed | string lookup and fixed rules over the source bytes; **the model's reading is never its own check** |
| **pay** | the same Claude reading (a range) | Lever: equality with `salaryRange`. Others: both numbers must sit in a sentence with a **pay phrase** (review C6), otherwise `cannot_check`; since R2, "no pay" **fails** if any pay-phrase sentence has an amount | a changed or invented number; a dollar figure that isn't pay; pay Claude missed | the source field, or source bytes plus a fixed rule |
| **summary counts** | a fresh Claude session writing the run summary from the records (`prompts/summary_v1.md`) | `evidence.recount()`: every count, and every number in the prose, must equal the recount from the traces and diffs | **"42 in the trace, 99 in the claim"** | arithmetic over the trace, not a model re-reading its own summary |

## The checks that ran, and their output

| # | Check | Ran on | Result | Evidence |
|---|---|---|---|---|
| 1 | **live**: per-posting GET | 10 disappeared Greenhouse postings (worker A's cap) | **10 × 404 → `gone`**; the 20 others `unchecked` (cap). The 12 kept postings are all Snowflake, so `cannot_check` ("present in today's list"; Ashby has no per-posting check) | `worker_A.json` → `liveness` |
| 2 | **new**: second-method recompute | all three boards | **identical** four sets on figma, spotify, snowflake (memory v1) | `worker_*.json` → `boards.*.new_check` |
| 3 | **remote**: structured field | 12 kept postings | **8 failed, 4 cannot_check, 0 verified** (details below) | `worker_B.json` → `claims` |
| 4 | **sponsorship**: verbatim + rule | 12 kept postings | 12 × `does_not_say` with no quote: verified (in the run, by the rule as first written; re-checked after R1 by a whole-text search that could fail, still verified) | `worker_B.json`; `recheck_s6_reopen_R1_R2.json` |
| 5 | **pay**: field / pay-phrase rule | 12 kept postings | 12 × "no pay": `cannot_check` in the run; after R2, **12 verified** (no pay-phrase sentence with an amount) | same |
| 6 | **summary recount** | the real day-2 summary | **pass**: 0 mismatches over 23 counts and the prose | `coordinator.json` → `S7->S8 recount` |
| 7 | **summary recount, PLANTED error** | a copy of the real summary with one number changed | **caught twice**: `ashby:snowflake.new` trace 77, summary 134, in both the counts and the prose. The wrong version (no recount) would have published it | `out/experiments/planted_error.json` |

### What the 8 "failed" remote claims actually are
Every one is the same case. **Claude said `not_stated`, and the employer's field says `remote` (5) or `onsite` (3).** Claude was given only the posting text, and on these postings the text doesn't say where the work happens. The field does. So the check caught a claim that was **incomplete, not a misreading**: the generator couldn't see the employer's other statement. That is still a real failure for anyone relying on the claim, and it's why the field, not the reading, should decide remote status where a field exists.

The 4 `cannot_check`: two postings where Ashby's fields **disagree** (`workplaceType=Hybrid`, `isRemote=True`; review C4's rule firing on real data), and two with no `workplaceType` at all.

### What the matrix does not show on this run
- **The "live" check on new postings (review C2) never fired on Greenhouse or Lever.** No posting on those boards was kept on day 2, so every live claim on the shortlist was on Ashby, where no per-posting check exists.
- **No sponsorship or pay statement was present** in any of the 12 kept postings. The checks were exercised on real "absent" cases. They failed only on constructed text in the tests, and on the hypothetical sweep in section 10 of PLAN.md (R1 would reject 45 false "does not say" claims on day-2 postings, R2 106 false "no pay" claims).

> **My view:** ____________
