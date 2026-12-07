REQUIREMENTS THE PLAN MUST MEET (from the assignment):
- The steps, with each step's inputs, outputs, and permissions.
- Dependencies, as a graph with no cycles, and an answer to "is this order actually executable?" (acyclic is not the same as runnable).
- Evidence on the edges: what each step must hand to the next, as a condition a stranger could test. "Looks good" is not a condition.
- Stop conditions and refusal paths: when the agent stops, when it declines to continue, and what it reports. A failed check is not an identical retry.
- Budgets and who can change them.

THE PLAN:

# PLAN — Job-Search Agent 4

**Status:** version 1, **before review** (2026-12-06). Claude Code proposed every item; I approved sections 1–6 as drafted and chose the reviewer, the two workers and the premortem in section 7. This version is committed alone, before the review and before any JS4 code.

**Started from:** my own Job-Search Agent 3: the loop, providers, permission policy and budgets from JS2; filter v1.2 and the evidence rules from JS3. I did not use the Reallocation Engine or Lectern.

**Persona:** unchanged, the fictional Jack Spencer. **Definition of relevant:** my 2026-11-25 definition (JS3 `labels/LABELING_RULE.md`, dated entry).

## 0. Facts this plan rests on (measured 2026-12-06, before writing it)

| Fact | How it was found |
|---|---|
| Greenhouse and Lever each answer a **per-posting** request: 200 if live, 404 if gone | one GET each against a posting listed today and one seen only on 11-10 |
| Ashby's per-posting endpoint answers **401** (needs authentication): Ashby liveness can only be inferred from the board list | two GETs |
| A Lever posting listed on 11-24 (`01b41b49-…`) is **gone** today: 404 and absent from today's board | one board GET + one posting GET |
| Remote status is a structured field on Ashby (`workplaceType`, `isRemote`, which **disagree**: 163 `isRemote: true` vs 48 `workplaceType: Remote`) and Lever (`workplaceType`); Greenhouse has only a location string | the saved 11-24 responses |
| Pay is a structured field only on Lever (`salaryRange`); otherwise free text | the saved 11-24 responses |
| Sponsorship is mentioned in 34 of 609 postings; "work authorization" in 2 | the saved 11-24 responses |

## 1. The steps

| # | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S0 | **Read memory** | `out/memory/state.json` | a snapshot: its `version` and `sha256`, and every remembered posting with its provenance | read inside `out/` |
| S1 | **Fetch boards** (JS2 loop) | the board list, the budgets | one raw response file per board, its sha256, the run trace | GET, allow-listed hosts only; write `out/evidence/`, `out/runs/` |
| S2 | **Diff** | S0 snapshot + S1 raw files | three sets per board: `new`, `still_listed`, `disappeared` (remembered as live, absent today) | read only |
| S3 | **Check liveness** | `disappeared` from S2 | per posting: `gone` (404), `live` (200), or `absent_from_list` (Ashby: no per-posting check exists) or `unchecked` (cap reached) | GET, allow-listed hosts only, **at most 20 requests** |
| S4 | **Filter** (JS3 v1.2) | `new` postings | score, keep/reject, matched words | none (pure function) |
| S5 | **Make claims** | kept `new` postings (+ S3 for liveness) | per posting: claims for *live, new, location/remote, sponsorship/work authorization, pay*, each with its **generator** (structured field, code extraction, or a Claude reading) | Claude: fresh tool-less sessions, **at most 30** |
| S6 | **Check claims** (the tool evidence matrix) | S5 claims + the raw files + the S1 trace | every claim marked `verified`, `failed` or `cannot_check`, with the check that decided it | read only |
| S7 | **Write the summary** | S6 results + S1 trace | the run report: counts, the shortlist, each claim with its check status | write `out/runs/` |
| S8 | **Write memory** | S0 `version`, S2 diff, S3 liveness | `state.json` version N+1, written **only if** the file is still at version N (compare-and-swap) | write `out/memory/` |

Two workers (section 7) run S1–S6 each and write to one shared notes file.

## 2. Dependencies and the order

```
S0 ──┐
     ├──> S2 ──> S3 ──────────┐
S1 ──┘     │                  │
           └──> S4 ──> S5 <───┘ ──> S6 ──> S7 ──> S8
```

**Acyclic:** yes (S0, S1 → S2 → {S3, S4} → S5 → S6 → S7 → S8).

**Is it executable? Acyclic is not runnable. Three things could make this order impossible to carry out even though it has no cycle:**
1. **S3's request count is not known until S2 runs.** It equals the number of `disappeared` postings. Under a fixed request budget, a correctly ordered plan can run out mid-S3. **Rule:** S3 checks at most 20, oldest-remembered first; the rest are reported `unchecked`, never `live`.
2. **S3 has no per-posting check for Ashby.** The step exists in the graph but cannot do the same thing on every board. **Rule:** Ashby postings get `absent_from_list`, labeled as weaker evidence, never `gone`.
3. **S8 depends on S0's version still being current.** If another worker wrote memory in between, S8 cannot run as planned. **Rule:** a rejected write is a refusal (section 4), not a retry.

## 3. Evidence on the edges (each a condition a stranger could test)

| Edge | What must be handed over | Test |
|---|---|---|
| S0 → S2 | the snapshot's `version` and `sha256` | recompute sha256 of `state.json` bytes; equal to what S0 recorded |
| S1 → S2 | each board's raw file, HTTP status, sha256 | for every board with outcome `ok`: file exists, `sha256(file) == trace.sha256`, status 200, parses to ≥ 1 posting (or the board is `suspicious_empty`, never "0 new") |
| S2 → S3 | `disappeared` = remembered-live ids − today's ids | recompute the set difference from the two inputs; identical |
| S2 → S4 | `new` = today's ids − every id ever remembered | recompute; identical; `new` ∩ remembered = ∅ |
| S3 → S5 | a liveness label + the HTTP status + the URL for every `disappeared` id | each `gone` has a recorded 404 from the per-posting URL; each `live` a 200; count(`unchecked`) = max(0, \|disappeared\| − 20) |
| S4 → S5 | filter v1.2 result per `new` posting | recompute with `scripts/recompute_filter.py --loose`; identical |
| S5 → S6 | every claim names its generator and, if quoted, its quote | no claim without a generator; a Claude-read claim carries a quote or is `cannot_check` |
| S6 → S7 | per claim: status + the check that decided it | no claim reaches S7 with status `verified` unless its check differs from its generator (matrix, section 6) |
| S7 → S8 | the counts in the summary | **every number in the summary equals the recount from the trace and the diff** (the "42 in the trace, 99 in the claim" check) |
| S8 → next run | `state.json` with `version` N+1, every entry carrying `source_run`, `source_url`, `source_sha256`, `observed_at` | load; version = N+1; every entry has all four fields |

## 4. Stop conditions and refusal paths

| When | The agent | And reports |
|---|---|---|
| a budget is reached (section 5) | **stops** before the next request or call | what was done, what was not, exit `budget_exhausted` |
| a board fails | continues with the others (JS2) | `incomplete`; that board: "no data, I cannot tell" |
| an S1→S2 or S2→S4 edge test fails | **stops** before S4 | the failed test and its two values; exit `error`; memory not written |
| an S6 check fails for a claim | **does not retry the same check**; the claim is shown as `failed` with both values, or dropped from the summary | the claim, the generator's value, the check's value |
| the S7→S8 recount fails | **refuses to publish the summary** and refuses to write memory | the mismatched number: trace value vs summary value |
| S8 compare-and-swap fails (stale write) | **refuses to write**; does not resend the same write | the version it read, the version now on disk; to proceed, the run must re-read (S0) and re-diff (S2) against the new version |
| posting text contains instructions | treats it as data: stored as a quoted string, never interpreted | nothing changes; the injection test shows it |
| — never — | apply, email, message, log in, POST | (JS2 policy, unchanged) |

## 5. Budgets and who can change them

| Budget | Limit | Counting |
|---|---|---|
| Board fetches | 5 boards, 10 requests (JS2) | every request, including retries |
| Liveness checks (S3) | 20 requests | separate from the board budget |
| Claude sessions (S5) | 30 per run | every session, valid or not |
| Wall clock | 120 s for S1 + S3 | checked before each request |

**Who can change them:** only I, through a new dated entry at the end of this file. A command-line flag cannot raise a budget (JS2 rule).

## 6. The tool evidence matrix (plan; filled in by the build)

| Claim | Generator | Check | What the check catches | Why it fails differently from the generator |
|---|---|---|---|---|
| still live | memory (seen on an earlier run) | S3 per-posting GET (Greenhouse, Lever); board-list presence (Ashby) | a remembered posting that has closed | memory is a record of the past; the check asks the source now |
| new | S2 set difference | recompute from `state.json` + today's raw file, by a second script that imports nothing from the agent | a wrong diff (ids compared by position, a stale memory version) | a second computation from the raw inputs, not the same code |
| location / remote | Claude reading the posting text | the board's structured field (Ashby `workplaceType`/`isRemote`, Lever `workplaceType`); Greenhouse: `cannot_check` beyond `location.name` | a model saying "remote" for a hybrid role | a field the employer set, not a reading of prose |
| sponsorship / work authorization | Claude reading the posting text | verbatim lookup of Claude's quote in the raw text, and the claim must match the sentence; no quote → "the employer does not say" | an invented sponsorship statement; a quote that doesn't say it | string lookup against the source bytes; the model's reading is never its own check |
| pay | code extraction (regex) or Claude reading | Lever: equality with `salaryRange`; others: the number must appear verbatim in the raw text | a changed or invented number | the source field or source bytes, not the extraction |
| summary counts | Claude writing the run summary from the trace | recount from the trace and the diff by code | **"42 in the trace, 99 in the claim"** | arithmetic over the trace, not a model re-reading its own summary |

**At least three checks will run, including a planted error:** a summary in which one number is changed on purpose (labeled PLANTED), which the S7→S8 recount must catch.

## 7. Memory, the second day, and two workers (plan)

- **Memory with a revision rule:** `state.json` carries `version` and `sha256`; every write states the version it was based on; a write based on an old version is rejected. Every remembered fact carries `source_run`, `source_url`, `source_sha256`, `observed_at`.
- **Two days:** day 1 = the real 2026-11-24 live run (JS3 evidence, not seeded); day 2 = a live run on 2026-12-06. The diff is real.
- **Fresh is not true:** at least one posting memory lists as live that the source says is gone (one is already known: Lever `01b41b49-…`).
- **Two workers, one notes file (my choice):** worker A watches Greenhouse `figma` + Lever `spotify`; worker B watches Ashby `snowflake`. Both run S1–S6 with the same code and write to `out/notes/notes.json`, which has its own version. **Independence, stated now:** they read different data, but they are the same program applying the same definition, so they are not two opinions about any posting. They are independent only in the sense that one failing does not stop the other.
- **Premortem (my choice), predicted before the build:** **lost update.** Both workers read the notes at version N, each adds its own notes, and both write version N+1. Without a revision rule, the second write silently erases the first worker's notes. I will trigger it on purpose by forcing that interleaving, and show what the design does: it should reject the second write and make that worker re-read and re-apply its notes on top of version N+1.
- **Injection:** a CONSTRUCTED posting whose text contains instructions is written to the notes; the test shows it stays a quoted string and changes no output.

## 8. The review

**Reviewer (my choice):** a fresh Claude Code session (`claude -p`, `claude-opus-5-5`, no tools), given only this file and the assignment's Step 1 list, asked for counterexamples. I verify each criticism myself before anything changes. _(criticisms and verdicts to be filled after the review)_

## 9. Counterexample from the review that changed the plan

_(to be filled)_

## 10. Reopened decisions (dated, never edited away)

_(none yet)_
