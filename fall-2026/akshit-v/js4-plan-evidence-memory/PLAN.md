# PLAN — Job-Search Agent 4

**Status:** version 2 (2026-12-06), **after review**, before any JS4 code. Version 1, the version that was reviewed, is commit `d4d934b`; the review is commit `078cb35`. Claude Code proposed every item. I approved sections 1–6 of version 1 as drafted, chose the reviewer, workers and premortem, and verified each of the reviewer's eight criticisms myself (section 8). What changed between versions 1 and 2 is exactly what section 8 lists (`git diff d4d934b -- PLAN.md`). From here on, a plan change is a dated entry in section 10, never a silent edit.

**Started from:** my own Job-Search Agent 3: the loop, providers, permission policy and budgets from JS2; filter v1.2 and the evidence rules from JS3. I did not use the Reallocation Engine or Lectern.

**Persona:** unchanged, the fictional Jack Spencer. **Definition of relevant:** my 2026-11-25 definition (JS3 `labels/LABELING_RULE.md`, dated entry).

## 0. Facts this plan rests on (measured 2026-12-06, before writing it)

| Fact | How it was found |
|---|---|
| Greenhouse and Lever each answer a **per-posting** request: 200 if live, 404 if gone | one GET each against a posting listed today and one seen only on 11-10 |
| Ashby's per-posting endpoint answers **401** (needs authentication): Ashby liveness can only be inferred from the board list | two GETs |
| A Lever posting listed on 11-24 (`01b41b49-…`) is **gone** today: 404 and absent from today's board | one board GET + one posting GET |
| Remote status is a structured field on Ashby (`workplaceType`, `isRemote`) and Lever (`workplaceType`); Greenhouse has only a location string. On Ashby the two fields **disagree on 115 postings** (`isRemote: true` with `workplaceType: Hybrid`) | the saved 11-24 responses |
| Pay is a structured field only on Lever (`salaryRange`); otherwise free text | the saved 11-24 responses |
| Sponsorship is mentioned in 34 of 609 postings; "work authorization" in 2 | the saved 11-24 responses |

## 1. The steps

**Roles (C7).** One **coordinator** runs S-1, S0, S7 and S8, once per run. Two **workers** run S1–S6, each on its own boards: worker A on Greenhouse `figma` + Lever `spotify`, worker B on Ashby `snowflake`. Workers write only to the shared notes file (section 7). Only the coordinator writes `state.json`.

| # | Step | Run by | Inputs | Outputs | Permissions |
|---|---|---|---|---|---|
| S-1 | **Bootstrap memory** (once, C8) | coordinator | the saved 2026-11-24 raw responses (JS3 run `20261125T023341Z`) and the 11-10 run | `state.json` **version 1**: every posting ever seen, with `status` (`live` if in the 11-24 lists, else `absent_from_list`) and provenance | read the saved evidence; write `out/memory/` |
| S0 | **Read memory** | coordinator | `state.json` | snapshot: `version`, `sha256`, every entry with provenance. **Refuses to run if the file is missing** ("run S-1 first") | read inside `out/` |
| S1 | **Fetch boards** (JS2 loop) | each worker | its boards, its budget share | one raw file per board, its sha256, the trace | GET, allow-listed hosts only; write `out/evidence/`, `out/runs/` |
| S2 | **Diff** (C3) | each worker | S0 snapshot + its raw files | four sets per board: `new` (never remembered), `still_listed` (remembered live, present), `reappeared` (remembered not live, present), `disappeared` (remembered live, absent) | read only |
| S3 | **Check liveness** (C2, C5) | each worker | kept `new` postings (from S4) first, then `disappeared` oldest-remembered first | per posting: `live` (200), `gone` (404), `absent_from_list` (Ashby: no per-posting check), `error` (any other status or a timeout, recorded), `unchecked` (cap or clock reached) | GET, allow-listed hosts only, **≤ 10 requests per worker** |
| S4 | **Filter** (JS3 v1.2) | each worker | `new` + `reappeared` postings | score, keep/reject, matched words | none (pure function) |
| S5 | **Make claims** | each worker | kept postings + S3 liveness | per posting: claims for *live, new, location/remote, sponsorship/work authorization, pay*, each naming its **generator** | Claude: fresh tool-less sessions, **≤ 15 per worker** |
| S6 | **Check claims** (the matrix, section 6) | each worker | S5 claims + raw files + trace | every claim `verified`, `failed` or `cannot_check`, with the check that decided it | read only |
| S7 | **Write the summary** | coordinator | both workers' S6 output + both traces | the run report: counts, shortlist, each claim with its status; written by Claude from the traces, then recounted | write `out/runs/`; Claude: 1 session (counted in the 30) |
| S8 | **Write memory** (C1) | coordinator | S0 `version`, both diffs, both S3 results | `state.json` version N+1, through the write protocol in section 7 | write `out/memory/` |

Because S3 needs S4's kept `new` postings, the order inside a worker is S1 → S2 → S4 → S3 → S5 → S6.

## 2. Dependencies and the order

```
                   ┌──────────── worker A (figma, spotify) ────────────┐
S-1 ──> S0 ──┬──>  │ S1 ──> S2 ──> S4 ──> S3 ──> S5 ──> S6            │ ──┐
             │     └───────────────────────────────────────────────────┘   ├──> S7 ──> S8
             └──>  │ S1 ──> S2 ──> S4 ──> S3 ──> S5 ──> S6  (worker B)  │ ──┘
```

**Acyclic:** yes. S-1 → S0 → {A: S1→S2→S4→S3→S5→S6, B: same} → S7 → S8. The two workers have no edge between them except the shared notes file, which is a resource with its own write protocol, not a data dependency.

**Is it executable? Acyclic is not runnable. Five things could make this order impossible to carry out even though it has no cycle:**
1. **S3's request count is unknown until S2 and S4 run.** It equals kept `new` + `disappeared`. **Rule:** each worker checks at most 10, in the order above; the rest are `unchecked`, never `live`.
2. **S3 cannot do the same thing on every board.** Ashby has no per-posting check. **Rule:** Ashby postings get `absent_from_list` or, for new ones, "present in today's list", labeled as weaker evidence; never `gone`.
3. **S8 depends on S0's version still being current**, and two processes can race for the file. **Rule:** the write protocol in section 7 (lock, re-read, atomic rename); a stale write is refused, never resent.
4. **S0 has nothing to read on the first JS4 run.** **Rule:** S-1 builds version 1 from the saved 11-24 evidence; S0 refuses to run without it.
5. **Network behavior produces states other than 200/404** (429, 5xx, timeouts). **Rule:** S3 labels them `error` with the status, and the edge test counts them.

## 3. Evidence on the edges (each a condition a stranger could test)

| Edge | What must be handed over | Test |
|---|---|---|
| S-1 → S0 | `state.json` v1 | version = 1; entries with `status: live` = the number of postings in the 11-24 raw files (146 + 92 + 371 = 609); every `source_sha256` equals sha256 of the file it names |
| S0 → S2 | snapshot `version` and `sha256` | recompute sha256 of `state.json` bytes; equal |
| S1 → S2 | each board's raw file, HTTP status, sha256 | for every board with outcome `ok`: file exists, `sha256(file) == trace.sha256`, status 200, parses to ≥ 1 posting (else `suspicious_empty`, never "0 new") |
| S2 → S4, S3 | the four sets (C3) | **they partition the ids:** `new ∪ still_listed ∪ reappeared` = today's ids, pairwise disjoint; `still_listed ∪ disappeared` = remembered-live ids, disjoint; recomputed by a second script from the raw inputs, identical |
| S4 → S3, S5 | filter v1.2 result per posting | recompute with `scripts/recompute_filter.py --loose` (JS3); identical |
| S3 → S5 | a label, the HTTP status (or timeout) and the URL for every id S3 was given | every `live` has a recorded 200, every `gone` a 404 from the per-posting URL, every `error` its status; `live + gone + error + absent_from_list + unchecked` = ids given; `unchecked` > 0 only if the cap or clock was reached |
| S5 → S6 | every claim names its generator; a Claude-read claim carries a quote or says "the posting does not say" | no claim without a generator |
| S6 → S7 | per claim: status + the check that decided it | no claim is `verified` by a check that is the same as its generator (matrix, section 6); every `failed` claim keeps both values |
| S7 → S8 | the summary's numbers | **every number in the summary equals the recount from the traces and diffs** (the "42 in the trace, 99 in the claim" check) |
| S8 → next run | `state.json` v N+1 | version = N+1; every entry has `source_run`, `source_url`, `source_sha256`, `observed_at`; the previous version is kept as `state.v{N}.json` |

## 4. Stop conditions and refusal paths

| When | The agent | And reports |
|---|---|---|
| a budget is reached (section 5) | **stops** before the next request or call | what was done, what was not; exit `budget_exhausted` |
| a board fails | continues with the others (JS2) | `incomplete`; that board: "no data, I cannot tell" |
| `state.json` is missing at S0 | **refuses to run** | "no memory: run S-1 first"; exit `error` |
| **any edge test in section 3 fails** (C5) | **stops before the next step**; memory is not written | the edge, the test, the two values; exit `error` |
| an S6 check fails for a claim | **does not retry the same check**; the claim is **shown as `failed`** with the generator's value and the check's value, **never dropped** (C5) | the claim, both values |
| the S7 → S8 recount fails | **refuses to publish the summary** and refuses to write memory | the mismatched number: trace value vs summary value |
| a write finds the file at a newer version than it read (stale write) | **refuses to write**; does not resend the same write | the version it read, the version on disk; to proceed it must re-read and re-apply its changes on top of the new version (that is a new write, not a retry) |
| a write cannot get the lock within 5 s | **refuses to write** | who holds the lock and since when; a lock older than 60 s is reported, never broken automatically |
| posting text contains instructions | treats it as data: a quoted string field, never part of an instruction | nothing changes; the injection test shows it |
| — never — | apply, email, message, log in, POST | (JS2 policy, unchanged) |

## 5. Budgets and who can change them

**Per run, shared between the workers (C7):**

| Budget | Per run | Split |
|---|---|---|
| Board fetches | 5 boards, 10 requests (JS2) | A: 2 boards, B: 1 board (+ the deliberate 404 board on A) |
| Liveness checks (S3) | 20 requests | 10 per worker |
| Claude sessions | 31 | S5: 15 per worker; S7: 1 |
| Wall clock | 120 s for S1 + S3 | per worker |

**Who can change them:** only I, through a new dated entry in section 10. A command-line flag cannot raise a budget (JS2 rule).

## 6. The tool evidence matrix (plan; filled in by the build)

| Claim | Generator | Check | What the check catches | Why it fails differently from the generator |
|---|---|---|---|---|
| still live | memory (seen on an earlier run), or today's board list for new postings | S3 per-posting GET (Greenhouse, Lever); for Ashby only "present in today's list" (weaker; labeled) | a remembered posting that has closed; a listed posting whose own URL is already gone | memory and lists are records; the check asks the posting's own URL now |
| new | S2 set difference | a second script that imports nothing from the agent recomputes the four sets from `state.json` and the raw files | a wrong diff (ids compared by position, a stale memory version) | a second computation from the raw inputs |
| location / remote | Claude reading the posting text | Ashby: `workplaceType` and `isRemote`; **if they disagree, `cannot_check` with both values** (C4). Lever: `workplaceType`. Greenhouse: `cannot_check` beyond `location.name` | a model saying "remote" for a hybrid role | a field the employer set, not a reading of prose |
| sponsorship / work authorization | Claude reading the posting text: `sponsors`, `does_not_sponsor`, `requires_authorization`, or `does_not_say`, with a quote | code (C6): (1) the quote is in the raw text verbatim; (2) a fixed rule over the quoted sentence: it must contain `sponsor` or `authoriz`; with a negation (`not`, `unable`, `cannot`, `won't`, `no`) it means `does_not_sponsor`, without one `sponsors`; the claim must equal the rule's result. No quote → only `does_not_say` passes | an invented statement; a quote that says the opposite | string lookup and a fixed rule over the source bytes; the model's reading is never its own check |
| pay | Claude reading the posting text (a range) | Lever: equality with `salaryRange`. Others (C6): both numbers must appear verbatim **in a sentence that also contains a pay phrase** (`base range`, `salary range`, `pay range`, `compensation`, `base salary`); otherwise `cannot_check` | a changed or invented number; a dollar amount that is not pay | the source field, or source bytes plus a fixed rule; never the reading itself |
| summary counts | Claude writing the run summary from the traces | recount from the traces and diffs by code | **"42 in the trace, 99 in the claim"** | arithmetic over the trace, not a model re-reading its own summary |

**At least three checks will run, including a planted error:** a copy of a real summary with one number changed on purpose (labeled PLANTED), which the S7 → S8 recount must catch.

## 7. Memory, the second day, two workers, and the premortem

- **The write protocol (C1), used for both `state.json` and `notes.json`:**
  1. create `<file>.lock` with exclusive create (`O_CREAT | O_EXCL`), recording who and when; if it exists, wait up to 5 s, then refuse;
  2. under the lock, **re-read** the file's `version`; if it differs from the version this write was based on, **refuse** (stale);
  3. otherwise write the new content to a temp file, then **atomically rename** it over the target;
  4. delete the lock.
  A check of the version *without* the lock (check-then-write) is the wrong version this replaces; the premortem shows both.
- **Memory with a revision rule:** `state.json` carries `version` and `sha256`; every entry carries `source_run`, `source_url`, `source_sha256`, `observed_at`; each version is kept.
- **Two days:** day 1 = the real 2026-11-24 live run (JS3 evidence, not seeded), turned into version 1 by S-1; day 2 = a live run on 2026-12-06. The diff is real.
- **Fresh is not true:** at least one posting memory lists as live that the source says is gone (one is already known: Lever `01b41b49-…`).
- **Two workers, one notes file (my choice):** worker A watches Greenhouse `figma` + Lever `spotify`; worker B watches Ashby `snowflake`. Both run S1–S6 with the same code and write to `out/notes/notes.json`, which has its own version. **Independence, stated now:** they read different data, but they are the same program applying the same definition, so they are not two opinions about any posting. They are independent only in the sense that one failing does not stop the other.
- **Premortem (my choice), predicted before the build:** **lost update.** Both workers read the notes at version N, each adds its own notes, and both write version N+1; the second write silently erases the first worker's notes. I will trigger it on purpose by forcing that interleaving, twice: once with the check-then-write version (expected: A's notes lost) and once with the protocol above (expected: B's write refused as stale; B re-reads N+1, re-applies its notes, and writes N+2).
- **Injection:** a CONSTRUCTED posting whose text contains instructions is written to the notes by a worker; the test shows it stays a quoted string and changes no output.

## 8. The review

**Reviewer:** a fresh Claude Code session (`claude -p`, `claude-opus-5-5`, `--safe-mode`, no tools, no session persistence), 2026-12-06 13:36 UTC. It was given only version 1 of this file and the assignment's Step 1 list, and asked for counterexamples, not approval (`review/reviewer_system_prompt.md`, `review/reviewer_user_message.md`). Its full reply is `review/claude_review_20261206T133617Z.md`, committed before any criticism was acted on (`078cb35`).

**Verified by me:** Claude Code also gave me its read of each criticism, and tested two against the 11-24 data: C4 holds on 115 Ashby postings; C6's specific example ("401(k) match up to $6,000") does not occur in that data, but its structural point holds. I verified C1, C2, C3, C5 and C6 on the first pass, and C4, C7 and C8 on a second pass after Claude Code pointed out that C8 would block the first run.

| # | Criticism (reviewer's words, shortened) | My verdict | What changed in version 2 |
|---|---|---|---|
| C1 | compare-and-swap as written is check-then-write: both workers pass the check and the second write erases the first, so the premortem's lost update still happens | **verified** (first pass) | section 7 write protocol: exclusive lock, re-read under the lock, temp file + atomic rename; refusal rows for stale writes and a held lock |
| C2 | no step can check "live" for the new postings that reach the shortlist | **verified** (first pass) | S3 now checks kept `new` postings first, then `disappeared`; inside a worker, S4 runs before S3 |
| C3 | a posting that reappears falls into none of the three sets | **verified** (first pass) | fourth set `reappeared`; the S2 edge test is now a partition test; `reappeared` goes to S4 |
| C4 | no rule when Ashby's `isRemote` and `workplaceType` disagree | **verified** (second pass) | disagreement means `cannot_check`, with both values reported |
| C5 | S3 has no label for 429 or timeouts; most edge failures have no stop row; "failed or dropped" undecided | **verified** (first pass) | S3 label `error`; one stop row for every edge-test failure; failed claims are shown, never dropped |
| C6 | the regex pay check can never fail; the sponsorship "must match the sentence" check has no one to run it | **verified** (first pass) | pay: numbers must sit in a sentence with a pay phrase, otherwise `cannot_check`; sponsorship: a fixed code rule (keyword + negation) over the quoted sentence |
| C7 | no owner for S0/S7/S8 with two workers; budgets per worker or per run | **verified** (second pass) | one coordinator runs S-1, S0, S7, S8; budgets are per run and split between the workers. **One budget number changed:** Claude sessions 30 → 31, so S7's summary has its own session instead of taking one from a worker |
| C8 | day-1 memory does not exist and no step creates it | **verified** (second pass) | step S-1 builds version 1 from the saved 11-24 evidence, with its own edge test; S0 refuses to run without it |

## 9. The counterexample from review that changed the plan

**C1, the lost update.** Version 1 said S8 writes "only if the file is still at version N (compare-and-swap)", and section 7 chose the lost update as the premortem failure the design would prevent. The reviewer's counterexample: worker A reads the notes at version 7 and checks that they are still at 7; worker B does the same; A writes version 8; B writes version 8 over it. Both passed the check, because checking and writing are two separate steps and nothing stops the other process between them. **The design meant to prevent my premortem failure would have produced exactly that failure.** Version 2 replaces the check with a write protocol in which the re-read and the write happen under an exclusive lock, with an atomic rename. The premortem now runs both the check-then-write version and the locked version, to show the difference instead of assuming it.

## 10. Reopened decisions (dated, never edited away)

### R1 and R2, 2026-12-06: two checks that could not fail on their most common claim (my decision: reopen and fix both)

**Found by:** the day-2 live run `20261206T135829Z`, after it finished. All 12 kept postings came back with sponsorship `does_not_say` (no quote) and no pay.
- **R1, sponsorship.** Section 6 as written: "No quote → only `does_not_say` passes." So a `does_not_say` claim passed **without the text being read**; "12/12 verified" could not have caught Claude missing a real "we cannot sponsor" sentence. The reviewer did not catch this (C6 covered the quoted case only).
- **R2, pay.** A "no pay stated" claim was always `cannot_check`, though it can be checked by reading the text.
- **What changed (`agent4/evidence.py`, tests in `tests/test_evidence.py`):**
  - R1: a `does_not_say` claim now **fails** if any sentence of the raw text mentions `sponsor…`, `visa`, `work authoriz…`, `authorized to work` or `right to work`, and is verified only if none does.
  - R2: a "no pay" claim now **fails** if any sentence holds a pay phrase and an amount, and is verified only if none does.
- **Measured on the same inputs, offline** (`scripts/recheck_s6.py`, no new fetch or Claude call; `out/runs/20261206T135829Z/recheck_s6_reopen_R1_R2.json`): sponsorship 12 verified → 12 verified, now by a check that could have failed; pay 12 `cannot_check` → 12 verified.
- **The new checks can fail on real text:** applied to a hypothetical `does_not_say` / "no pay" claim on every day-2 posting, R1 would reject 15 (Figma), 6 (Spotify) and 24 (Snowflake) postings, and R2 would reject 76, 25 and 5 (`recheck_s6_can_it_fail.txt`).
- **The day-2 run itself is not re-run or edited.** Its recorded statuses stay as they were; the re-check is a separate file.

### Correction, 2026-12-06: section 0 missed Greenhouse pay

Section 0 says pay is "otherwise free text" and my pre-plan survey found "$… – $…" ranges in 21 Lever and 7 Ashby postings and **none on Greenhouse**. The survey pattern allowed "-", "–" or "to" between the numbers; Figma writes "Annual Base Salary Range: $165,000 **—** $190,000 USD" with an em dash (U+2014). R2's search finds such a sentence in **76 of 132** Figma postings on day 2. The section 0 table is left as written; this entry corrects it. No kept posting on day 2 was a Figma posting, so no claim in the run was affected.
