# PLAN: one search run of Job-Search Agent 4

Written 2026-12-06, before any JS4 agent run. The machine-readable copy is `plan.json`. `src/plan-check.mjs` checks the plan, and `test/plan.test.mjs` checks `plan.json` itself. Later changes go in **Revisions** at the end, dated, and this text is not edited to look as if it had always been right.

A run watches two public boards: Greenhouse `stripe` (`gh-stripe`) and Lever `spotify` (`lv-spotify`), listed in `config/boards.json`. For each posting, the run decides which claims it can back with evidence and updates a shared, versioned memory of postings already seen. It never applies, emails, messages, or logs in. It sends only HTTPS GET requests, to two hosts.

## 1. Steps

`{run}` is the run id, `<UTC stamp>-<label>`. Every per-run file is under `evidence/runs/{run}/`. Each step also appends its events to `evidence/runs/{run}/trace.jsonl`.

| # | Step | Does | Inputs | Outputs | Network | Writes | claude -p |
|---|---|---|---|---|---|---|---|
| 1 | `load_config` | reads the budget, the permissions and the boards; refuses a board whose host is not allowed; opens the trace | `budget.json`, `config/permissions.json`, `config/boards.json` | `context.json`, `trace.jsonl` | none | `evidence/runs/{run}/` | no |
| 2 | `read_memory` | reads `state/memory.json` (an absent file means a baseline run), verifies its content hash, and snapshots it with its version | `state/memory.json` (optional) | `memory-before.json` | none | `evidence/runs/{run}/memory-before.json` | no |
| 3 | `fetch_listing` (per board) | GETs the public listing through the JS2 policy session. A SEEDED run copies a saved raw response from `data/seed/` and sends no request | `context.json`, `data/seed/` (seeded only) | `raw/<board>.json` + sha256 in the trace | `boards-api.greenhouse.io`, `api.lever.co` | `evidence/runs/{run}/raw/` | no |
| 4 | `normalize` (per board) | turns the raw body into postings `{id, board, title, location, department, text, url}`, each with provenance (JS3 `src/normalize.mjs`) | `raw/` | `postings.json` | none | `evidence/runs/{run}/postings.json` | no |
| 5 | `score` | runs the JS3 filter (FILTER.md v1.1.0-e) on every posting and shortlists the top keep/cannot_tell postings, at most `max_claude_calls` of them | `postings.json`, `FILTER.md`, `persona/persona-prefs.json` | `scores.json` | none | `evidence/runs/{run}/scores.json` | no |
| 6 | `extract_claims` | one tool-less `claude -p` call per shortlisted posting. The posting goes in as an escaped JSON data field, never as instructions. The call returns location/remote, sponsorship/work-authorization (verbatim quote), and pay claims | `scores.json`, `postings.json`, `prompts/extract.v1.md` | `claims.json` | none | `evidence/runs/{run}/claims.json` | **yes** |
| 7 | `diff` | compares today's listing ids with the ids the memory lists as live: added, removed, kept | `postings.json`, `memory-before.json` | `diff.json` | none | `evidence/runs/{run}/diff.json` | no |
| 8 | `verify_liveness` (per board) | re-fetches single postings by id, separately from the listing (removed ids first, then shortlisted ids): 200 means live, 404 means gone, anything else means unconfirmed | `diff.json` | `liveness.json` | `boards-api.greenhouse.io`, `api.lever.co` | `evidence/runs/{run}/liveness.json` | no |
| 9 | `verify_claims` | checks each claim against the saved source, not against the model: quote-grounding, pay, location | `claims.json`, `raw/`, `postings.json` | `verdicts.json` | none | `evidence/runs/{run}/verdicts.json` | no |
| 10 | `commit_memory` | compare-and-swap write of `state/memory.json` with `expectedVersion` set to the snapshot's version; provenance on every fact | `memory-before.json`, `diff.json`, `liveness.json`, `verdicts.json` | `state/memory.json`, `state/versions/` | none | `state/` | no |
| 11 | `summarize` | writes the counts (listed, added, removed, live_checked, gone, claims_total, claims_supported) and the memory version | trace, `diff.json`, `liveness.json`, `verdicts.json`, `state/memory.json` | `summary.json` | none | `evidence/runs/{run}/summary.json` | no |
| 12 | `verify_summary` | recomputes every count from the trace and the saved files without importing the summarizer, and lists mismatches | `summary.json`, trace | `summary-check.json` | none | `evidence/runs/{run}/summary-check.json` | no |
| 13 | `report` | writes `REPORT.md`. If the summary check failed, the report withholds the summary and prints the mismatches | `summary-check.json`, `summary.json` | `REPORT.md` | none | `evidence/runs/{run}/REPORT.md` | no |

Files that exist before the run and that the agent only reads: `budget.json`, `config/permissions.json`, `config/boards.json`, `FILTER.md`, `persona/persona-prefs.json`, `prompts/extract.v1.md`. Two more may be absent: `state/memory.json` (absent means a first run) and `data/seed/` (needed only for a seeded run).

## 2. Dependencies

```mermaid
graph TD
  load_config --> read_memory
  load_config --> fetch_listing
  fetch_listing --> normalize
  normalize --> score
  normalize --> diff
  read_memory --> diff
  score --> extract_claims
  extract_claims --> verify_claims
  diff --> verify_liveness
  diff --> commit_memory
  verify_liveness --> commit_memory
  verify_claims --> commit_memory
  commit_memory --> summarize
  summarize --> verify_summary
  verify_summary --> report
```

### Is this order actually executable?

There are two questions, and `src/plan-check.mjs` answers them separately.

- **Acyclic:** does the graph have a topological order? It uses Kahn's algorithm; a cycle is printed with the steps on it.
- **Runnable:** can that order actually run? A plan is runnable only if all of these hold:
  - Every input of every step is produced by an **upstream** step (an ancestor in the graph) or exists before the run. "Earlier in one topological order" is not enough: two steps on parallel branches have no guaranteed order. `test/plan-check.test.mjs` has this exact case, *ACYCLIC BUT NOT RUNNABLE*: step `c` reads an artifact made by `d`, `d` hangs off `a`, and nothing makes `d` finish before `c`.
  - Every network host is on the allow-list in `config/permissions.json`.
  - Every write is under `evidence/runs/` or `state/`, never a protected path (`budget.json`, `plan.json`, `config/`, `PLAN.md`, `PREMORTEM.md`, `src/`, `test/`), and covers that step's declared outputs.
  - Every step that calls `claude -p` is allowed to.
  - Every tool file and binary (`node`, `claude`) exists.
  - The worst-case totals fit the budget: per-board request costs × boards, and claude calls per run.
  - Every dependency edge names an evidence predicate implemented in `src/edges.mjs`.

**The answer at this commit is: acyclic, yes; runnable, no.** The plan-check output is saved in `evidence/plan-check/`. The order is `load_config → read_memory → fetch_listing → normalize → score → diff → extract_claims → verify_liveness → verify_claims → commit_memory → summarize → verify_summary → report`. Worst case is 10 HTTP requests and 6 claude calls, both within budget. It is not runnable because 10 tool files (11 steps, since `src/memory.mjs` serves two) and `prompts/extract.v1.md` do not exist yet. No agent run starts until plan-check prints `runnable: YES`, and that output is saved too.

Two ordering details matter:

- `verify_claims` reads `raw/`, which is produced three steps up (`fetch_listing → normalize → score → extract_claims`). That path is what makes the input ready.
- `commit_memory` reaches `read_memory` only through `diff`. That path is what lets the compare-and-swap use the version that was actually read.

Plan-check cannot prove anything that only happens at run time: a host answering, `claude` working, wall time, or whether my predicates are the right ones. Those are the stop conditions in §4.

## 3. Evidence on the edges

Each edge has a predicate in `src/edges.mjs`, which the runner calls before a step consumes its inputs. `test/edges.test.mjs` shows each predicate passing on a good hand-off and failing on a broken one. A failure names the value it saw, so a stranger can re-run the same test on the same files.

| Edge | Predicate | The condition |
|---|---|---|
| `load_config → read_memory`, `load_config → fetch_listing` | `E_config` | budget fields are integers in range, and `max_retries` = 0; `permissions.hosts` is non-empty; every board's host is on the allow-list and its token matches `/^[a-z0-9-]{1,64}$/` |
| `fetch_listing → normalize` | `E_raw_listing` | the raw file exists; its sha256 equals the one in the trace; it parses as JSON; Greenhouse: `jobs[]` with N ≥ 1, each id matching `/^[1-9]\d*$/`; Lever: an array with N ≥ 1, each id a UUID string; no duplicate ids |
| `read_memory → diff` | `E_memory_read` | memory absent (a baseline), or all of: `version` is an integer ≥ 1; `content_hash` = sha256(canonical JSON of `postings`); every posting has ≥ 1 provenance record with `board`, `url`, `fetched_at` (ISO UTC), `run_id`, `method` ∈ api\|seeded\|model\|check, `source_file` |
| `normalize → score`, `normalize → diff` | `E_normalized` | postings count = raw count − postings skipped for a null id; ids are unique non-empty strings; every url is https; every `provenance.source_sha256` equals the raw file's sha256 |
| `score → extract_claims` | `E_scores` | exactly one score per posting id; decision ∈ keep\|cannot_tell\|reject; every shortlisted id is keep or cannot_tell; shortlist length ≤ `max_claude_calls` |
| `diff → verify_liveness`, `diff → commit_memory` | `E_diff` | added = listing ids − remembered live ids; removed = remembered live ids − listing ids; kept = the intersection; all recomputed from `postings.json` and `memory-before.json` and compared as exact sets |
| `extract_claims → verify_claims` | `E_claims` | claim ids are unique; every claim is about a shortlisted posting; type ∈ location\|remote\|sponsorship\|pay; method ∈ model\|rule; a sponsorship claim has a non-empty quote; a pay claim has `numbers[]` of finite numbers |
| `verify_liveness → commit_memory` | `E_liveness` | **Revised 2026-12-06 (Revision 1):** exactly one record per id to check; status ∈ live\|gone\|unconfirmed; live needs HTTP 200 from the single-posting endpoint; **gone needs HTTP 404 from the single-posting endpoint and nothing else**; reason `absent` (missing from today's listing) can only be unconfirmed; unconfirmed needs a reason; every url host is on the allow-list. *Was (commit `de620223`): "gone needs HTTP 404 or reason `absent`".* |
| `verify_claims → commit_memory` | `E_verdicts` | exactly one verdict per claim; verdict ∈ supported\|contradicted\|unsupported; each verdict names its check; a supported sponsorship quote has an integer offset into the source text |
| `commit_memory → summarize` | `E_commit` | the version in `state/memory.json` is greater than the version read at `read_memory`; the content hash is valid; every posting has provenance; `updated_by_run` = this run |
| `summarize → verify_summary` | `E_summary` | `summary.json` has `run_id` and the counts `listed`, `added`, `removed`, `live_checked`, `gone`, `claims_total`, `claims_supported`, each a non-negative integer |
| `verify_summary → report` | `E_summary_checked` | `summary-check.json` has `ok: true` and `mismatches: []` |

## 4. Stop conditions and refusal paths

A failed check is never followed by the same request or prompt again: `budget.json` sets `max_retries` to 0, and `E_config` rejects any other value. When a check fails, the run either stops that branch or switches to a *different* check, and the record says which.

Exit codes: 0 finished, 10 incomplete (some branch stopped or degraded), 11 budget exhausted, 12 refused or error, 13 summary withheld.

| Trigger | What the agent does | What it reports |
|---|---|---|
| Host not on the allow-list; a non-GET method, a path outside the routes, a redirect, or a credential header | refuses before sending (JS2 `checkRequest`); that board's later steps do not run; that board's memory is not touched. *Revision 1: this does not apply to a single-posting liveness fetch, which follows the liveness row below.* | `refused: <reason>` with the URL in the trace and the report; exit 12 if every board was refused, otherwise 10 |
| `E_config` fails | stops before any request | each failure; exit 12 |
| `E_memory_read` fails (hash mismatch, bad version, missing provenance) | refuses to diff or commit; never overwrites the memory it could not verify | the failures, plus the version and hash it found; exit 12 |
| Any other edge predicate fails | the consuming step and every step downstream of it do not run | the edge, the predicate, each failure; exit 10 |
| Listing fetch fails (404, 429, 5xx, timeout, transport) | no retry. That board's postings are **not** marked removed: a failed fetch is not evidence that a posting is gone | board disposition `error: <kind>`; memory unchanged for that board; exit 10 |
| **Revised 2026-12-06 (Revision 1), the single liveness rule:** a single-posting fetch that is refused by the policy, fails (429, 5xx, timeout, transport, any status other than 200 or 404), or is not sent because the liveness budget is spent | records `unconfirmed` with the reason. The listing fallback (is the id in today's listing?) is reported next to it but also yields `unconfirmed` only. **`gone` requires HTTP 404 from the single-posting endpoint; `live` requires HTTP 200 from it.** An unconfirmed result never sets live or gone in memory. *Was (commit `de620223`): "Liveness fetch fails, or the board's liveness budget is spent: degrades to a different, weaker check (is the id in today's listing?) and records `unconfirmed`", which E_liveness contradicted.* | per-id status, HTTP status, endpoint and reason; exit 10 |
| `claude -p` fails, returns malformed output, or the claude budget is spent | degrades to the rule extractor (`method: rule`) for that posting; the same prompt is never sent again | claim counts by method; failed outputs saved under the run's folder |
| A sponsorship/work-auth quote is not a verbatim span of the source | verdict `unsupported`; the claim is not shown as fact; nothing is re-asked | the claim, the quote, `not found in source` |
| Claimed pay numbers differ from the numbers in the source | verdict `contradicted`; pay is shown as not verified | claimed numbers vs source numbers |
| `STALE_WRITE` at `commit_memory` (the memory version moved since `read_memory`) | re-reads the newer memory, merges this run's facts into it (different input from the first attempt), and tries the compare-and-swap once with the new version. A second `STALE_WRITE` stops the commit with nothing written | both versions, what was merged, or `memory contention: nothing written`; exit 12 on the second |
| Request, claude-call or wall-time budget exhausted | starts no new work of that kind; remaining ids become unconfirmed and remaining claims rule-extracted; if wall time runs out, the run stops after the step in progress, and the memory is committed only if every edge into `commit_memory` passed | which budget, how much was used; exit 11 |
| A summary count differs from the trace | the report withholds the summary | each mismatch as `{field, trace, summary}`; exit 13 |
| Instruction-like text inside a posting | not a stop: posting text is data. It is stored as an escaped field, never spliced into a prompt as instructions, and changes no claim or memory state | flagged as `instruction_like_text` in the report |

The agent never applies, emails, messages, or logs in. There is no code path for it: the policy allows GET only, to two hosts, with no credential headers.

## 5. Budgets and who can change them

| Budget (`budget.json`) | Value | Why |
|---|---|---|
| `max_http_requests` | 12 | worst case 2 boards × (1 listing + 4 liveness) = 10; plan-check refuses a plan whose worst case is over the cap |
| `max_claude_calls` | 6 | one per shortlisted posting; the shortlist is capped at this number (`E_scores`) |
| `wall_seconds` | 180 | a whole run, both boards |
| `liveness_max_per_board` | 4 | removed ids first, then shortlisted ids; ids past the cap are unconfirmed, never assumed live |
| `max_retries` | 0 | a failed check is not retried identically; `E_config` accepts only 0 |

**Who can change them:** only me (Aravind), by a commit to `budget.json`. The agent reads it and cannot write it:

- `config/permissions.json` lists `budget.json` (and `config/`, `plan.json`, `src/`, `test/`) as protected.
- `src/plan-check.mjs` refuses any plan with a step that writes a protected path, and `test/plan.test.mjs` checks the real plan for this.
- The run-time write guard and the command-line flags (which may lower a budget for one run, never raise it) are still to be built: JS2's `src/policy.mjs` still hard-codes its limits (8 requests, 1 retry), and Phase 2 changes it to read `budget.json`.

## 6. Two watchers, one memory

Phase 4 runs two watchers that write to the same `state/memory.json`: the `gh-stripe` board and the `lv-spotify` board. Both go through `src/memory.mjs`, so the compare-and-swap in step 10 is the only thing that keeps one watcher from overwriting the other. The prediction about how this fails goes in `PREMORTEM.md`, committed before the failure is triggered.

## 7. Review

Status at this commit: not reviewed yet. The review, its reviewer, and my check of each criticism will be added here after it happens.

### Review, added 2026-12-06 (the plan reviewed is commit `de620223`)

**Reviewer:** a fresh Claude subagent launched by this Claude Code session on 2026-12-06. It was given only these paths: `PLAN.md`, `plan.json`, `budget.json`, `config/permissions.json`, `config/boards.json`, `src/plan-check.mjs`, `src/edges.mjs`, `src/policy.mjs`, and `evidence/plan-check/` (one file, `20261206T210008Z-phase1.txt`). It also had a review prompt drafted in a separate claude.ai chat. It is the same model family as the author, so it is not independent in model, only in context. Its reply is saved unedited in `evidence/review/20261206-claude-subagent-review.md` (commit `501a6e9c`).

The response ran about 730 words against a 500-word limit.

**My verification of #1, verbatim:**

"I checked #1 against the code myself on 2026-12-06. ROUTES in src/policy.mjs (lines 30–31) allows only the listing paths: /v1/boards/{token}/jobs for Greenhouse and /v0/postings/{token} for Lever. Line 75 requires an exact segment count, so a single-posting path like /v1/boards/stripe/jobs/{id} is denied as 'path not on the allow-list'. Every liveness fetch in step 8 would be refused. plan-check.mjs line 111 only compares network hosts, never paths, so it reports a plan runnable that the policy will block. Beyond what the review said, line 71 uses ROUTES.find by host, which returns only the first route for a host, so adding a second Greenhouse route would still not work unless matching tries every route for that host. PLAN.md also contradicts itself: line 105 says a failed liveness fetch falls back to checking today's listing and records unconfirmed, never gone, but E_liveness (line 86) accepts gone with reason 'absent', which is exactly what that fallback would produce. So a weaker check could write gone into memory."

**Also verified by me:**

- **#2.** `retriesPerBoard: 1` is at line 22, and line 153 allows one repeat of the same request. That is an identical retry, which breaks `max_retries: 0`. The request cap is the hard-coded `LIMITS.requests`, not `budget.json`. The policy-limits issue was flagged to me in a separate chat before the review, so I do not count it as a review finding.
- **#3.** `E_diff` at edges.mjs line 153 takes one global `listingIds`/`memoryLiveIds` with no board dimension. A failed Spotify listing therefore makes the recomputed "removed" contain every Spotify id: a correct diff fails the edge and a wrong one passes. That contradicts PLAN line 104.

**Rejected or deferred:**

- **#7 and #8: deferred to Phase 3.** #8 must be fixed before the seeded day-1 run. #7 stays open until `PREMORTEM.md` is committed.
- **#9 and #10: not fixed.** I will list them as Not checked.
- **#6: partly fixed** (empty `claims[]` fails its edge; a missing hash fails instead of skipping the check). The rest of #6 is deferred.

### Counterexample that changed the plan

None yet: the review has not happened.

Added 2026-12-06: **counterexample #1** from the review. A liveness fetch for a single posting is refused by the policy, and the weaker fallback could write `gone` into memory. What it changed is in Revision 1 below.

### Erratum, 2026-12-06

My verification note above cites "plan-check.mjs line 111" as the line that compares network hosts and never paths. The right line is **112**. In the reviewed commit `de620223`, line 111 is `const perm = s.permissions ?? {};`, and line 112 is the host comparison, `for (const h of perm.network ?? []) if (!hosts.has(h)) add('host_not_allowed', ...)`. The quoted note is left as I wrote it.

## Revisions

None at this commit.

### Revision 1, 2026-12-06: liveness (review counterexample #1)

**What was wrong.** Step 8 (`verify_liveness`) needs single-posting requests: `/v1/boards/{token}/jobs/{id}` on Greenhouse and `/v0/postings/{token}/{id}` on Lever. The JS2 policy allows only the two listing paths, and it matches the first route per host. Plan-check compared hosts but not paths, so it would have called a plan runnable that the policy blocks on every liveness fetch. Separately, §4 said a failed liveness fetch yields `unconfirmed`, while `E_liveness` (§3) accepted `gone` with reason `absent`, which is exactly what the listing fallback produces. A weaker check could have written `gone` into memory.

**What changed in the plan.**
1. There is now one liveness rule (§4, the revised liveness row). A refused or failed single-posting fetch, a fetch skipped because the budget is spent, and the listing fallback all yield `unconfirmed` only. `gone` requires HTTP 404 from the single-posting endpoint, and `live` requires HTTP 200 from it.
2. The `E_liveness` row in §3 now matches, and the §4 refusal row says it does not cover single-posting liveness fetches.
3. Code changes follow as separate test-first commits: single-posting routes in `src/policy.mjs`, with route matching that tries every route for a host; plan-check validating each step's declared request paths against the policy; `E_liveness` rejecting `gone` without a single-posting 404.

**Why.** Without this, every liveness fetch is refused, and the only path left to a `gone` verdict is the weakest check. "Fresh is not true" would then be demonstrated by a check that cannot tell a removed posting from a failed request.

The original rows are kept above as *Was* quotes, and the plan as reviewed is commit `de620223`.

### Revision 2, 2026-12-06: the other review fixes (#2, #3, #4, #5, part of #6) and the preflight gate

`plan.json` is now version 1.1.0; 1.0.0 is commit `de620223`. Each code change was test-first, and its red and green outputs are under `evidence/tests/`.

- **#2, budgets.** `src/policy.mjs` now reads its limits from `budget.json`, read-only (`loadBudget`, `validateBudget`). The old hard-coded `LIMITS.requests` (8) and `retriesPerBoard` (1) are gone. Retries now come from `max_retries`, which is 0, so a failed request is never re-sent identically. A flag can lower a limit, never raise it. Plan-check's worst case now counts retries: requests × (1 + `max_retries`).
- **#3, per-board diff.** `E_diff` is now checked per board. A board whose listing failed goes in `diff.excluded` and is left out of the diff, so none of its remembered ids is marked removed or kept. This replaces the §3 `E_diff` condition; the old text stays above.
- **#4, claude -p timeout.** Every `claude -p` call has a timeout of min(120 s, wall time left). A call that runs past it is killed and recorded as a timeout. When no wall time is left, the call is not started.
- **#5, the withheld summary.** The `report` step runs even after an upstream edge fails (`runs_on_upstream_failure`), as the one exception to the §4 rule that skips downstream steps. If `E_summary` or `E_summary_checked` fails, or `verify_summary` did not run, the report withholds the summary and the run exits 13.
- **#6, partly fixed.** `E_claims` now fails when the claims list is empty or a shortlisted posting has no claim. `E_raw_listing` now fails when no sha256 was recorded, instead of skipping the check.
- **Preflight gate.** `src/preflight.mjs` runs plan-check before any run, saves `plan-check.txt` in the run's folder, and refuses the run (exit 12) unless it prints `runnable: YES`.

Still open from the review: #6 (the rest), #7, #8, #9, #10, as listed in §7.

### Revision 3, 2026-12-06: an evidence-targets mode for one run (day 3b)

**Finding.** In the day-3 live run (`20261206T221652Z-day3-live`), all 6 claude calls succeeded. But the 6 postings the filter shortlisted (§1, step 5) contain no pay figure and no work-authorization sentence; the source scan is saved in that run folder. The model correctly returned only location claims. So quote-grounding and pay, the two checks that matter most for sponsorship and pay, have **never seen a live model claim**. The shortlist ranks postings by fit for the persona, and fit says nothing about whether a posting has the text those checks need.

**Change.**
- `plan.json` is now version 1.2.0. The `score` step gains a mode, `--evidence-targets <file>`. In that mode the filter still scores every posting, but the shortlist sent to `extract_claims` is a fixed list of postings, chosen before the run by a committed, deterministic scan:
  - postings with a pay pattern;
  - postings with work-authorization wording.
- `E_scores` changes in this mode only. Every shortlisted id must be in the targets file and in today's listing, and the shortlist is still capped at `max_claude_calls`. A targeted posting may have the decision `reject`.
- A target id missing from today's listing is recorded and skipped.
- **The mode is for one run (day 3b), labeled in its run id.** It is not the default.

**This reopens the step-5 shortlist decision.** Choosing what to extract by persona fit means the claim checks are exercised only by chance. Whether the default shortlist should also guarantee some posting with pay or work-authorization text is not decided here.

### Note, 2026-12-06 (after an external audit): where the ROUTES.find observation came from

In my verification of #1 (§7, quoted above and left unchanged), the sentence about line 71 ("ROUTES.find by host, which returns only the first route for a host") was not my own finding. It came from Claude, in a claude.ai chat, reading the grep output I pasted. I confirmed it at `src/policy.mjs:71` in the reviewed commit `de620223`.

### Status, 2026-12-06 (after an external audit)

- **#7** (the STALE_WRITE retry trusts unverified state): closed by the merge, `c70f79ad`. It re-reads memory through the integrity check before merging.
- **#8** (seeded runs write the shared memory): closed by the seed guard in `src/memory.mjs`, `f562cc9c` (16:37:49 ET), before the day-1 SEEDED run (`e2558d04`, 16:47:22 ET).
- **Still open:** the rest of #6 (`nullIdSkipped` is self-reported; `E_verdicts` never re-verifies the quote offset), #9 and #10.
- **plan-check** has printed `runnable: YES` since `9dd626d9`, 2026-12-06 16:42:08 ET (21:42:08Z).

### Revision 4, 2026-12-06: the STALE_WRITE merge row in §4 is refuted for overlapping boards

**Finding.** Premortem trigger #3 (`fc9a5ff7`, SIMULATED) refutes the §4 row that says a STALE_WRITE is handled by re-reading, merging and one more compare-and-swap. Two watchers on the same board: B re-applied its older listing onto A's newer memory and reset a posting A had found `gone` (single-posting 404) back to `live`. Both exited 0, and nothing reported the conflict. B's merged content hash equalled its first attempt's, so on an overlapping board the merge is in effect an identical retry, and A's update is lost.

**What changes.** The merge row holds only for watchers whose boards are disjoint (trigger #2, `f458a054`). For overlapping boards there is no safe merge in this plan.

**Not fixed.** A fix would need per-fact precedence (for example, a `gone` from a 404 is never reset by an older listing) or a refusal to merge when the boards overlap. Neither is built.
