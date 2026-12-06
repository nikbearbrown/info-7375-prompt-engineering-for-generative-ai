# PLAN.md — Job-Search Agent 4

**Decision owner:** Revan C.  
**Written:** November 28, 2026, 10:13 p.m. ET, before any JS4 run  
**Status:** v1, awaiting Claude's first review  
**Started from:** My JS2 collector (`jsloop/`, `GATE.md`, and the November 10 saved response) and JS3 filter v1 (`jsfilter/`, `FILTER.md`). JS4 adds a reviewed run plan, checks of posting claims, versioned memory, and two watchers sharing notes. I did not use the Reallocation Engine or Lectern code.

This is the decision record for work that has **not yet run**. Claude's `JS4_PLAN_BRIEF_CLAUDE.md` informed the outline and exposed choices; the decisions below are mine for review. The recorded v1 text stays visible if a review or run changes a decision. I will append a dated revision rather than rewrite the history. No Git commit is part of this plan while the no-commit instruction is in force.

## 1. Goal and scope

I will replay the saved JS2 responses as **seeded day 1**, then make a **live day-2** GET of the same three public boards. The run will filter postings, check consequential claims against saved source responses, update versioned memory only after the checks pass, and produce a diff and a summary whose numbers can be recomputed. The agent never applies, emails, messages, logs in, or submits a form. The persona is fictional; my real résumé, contacts, tracker, credentials, and private conversations are outside the run and the submission.

“Live” in an output means **present in a board response at its recorded fetch time**, not guaranteed open afterward. “New” means absent from the seeded November 10 response and present in the day-2 response, not newly published by the employer.

## 2. Steps, inputs, outputs, permissions

The only permitted live URLs are:

| Board | ATS | Exact GET URL |
|---|---|---|
| `klaviyo` | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs?content=true` |
| `duolingo` | Greenhouse | `https://boards-api.greenhouse.io/v1/boards/duolingo/jobs?content=true` |
| `patchmypc` | Lever | `https://api.lever.co/v0/postings/patchmypc?mode=json` |

The normal run cannot select JS2's demonstration-only missing board. A request must match the complete URL and method, use HTTPS, have no credentials or explicit port, and follow no redirect. Posting links found in responses are data, not permission to fetch them.

| # | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S0 | Preflight each run | This plan, the three exact URLs, budget, fictional `resumes/aarav-patel.json`, input and output paths | Selection and permission report, or an `error` stop | Read configuration and metadata; no network or state write |
| S1 | Replay seeded day 1 | `runs/js2/2026-11-10T06-33-08Z_normal.json` and its three `evidence/js2/2026-11-10T06-33-08Z_{klaviyo,duolingo,patchmypc}.body` files | Three observations labeled `seeded`; byte hashes | Read those four files only; write JS4 trace under `runs/js4/` |
| S2 | Fetch live day 2 | The three exact URLs after S1 has been recorded | HTTP results, raw response bytes, SHA-256 hashes, fetch times | One GET per URL; save bodies under `evidence/js4/` before parsing; write trace under `runs/js4/` |
| S3 | Parse and apply JS3 filter v1 | Saved bytes from S1 or S2; fictional persona | Provider-specific posting IDs and filter fates for W-GH and W-LV | Read saved bytes and persona; no network or state write |
| S4 | Extract proposed posting claims | Parsed postings and original saved bodies | Claim records with board, ID, source field path, source excerpt, and proposed value, or `unknown` | Read only; no new network permission |
| S5 | Check claims against saved sources | Claim records, original response bytes, raw ID sets | Evidence matrix results: supported, contradicted, or unknown, with check name | Read saved bytes; write check results under `runs/js4/`; no network |
| S6 | Propose a memory update | Supported claims, current memory version, watcher identity | `(expected_version, operations)` for the watcher's boards | Read `state/js4/postings.json`; no write yet |
| S7 | Commit or reject the update and append notes | Proposal and current state; `--approve-state-write` | New version or a logged stale-write rejection; one JSONL note per watcher | With the flag, write only `state/js4/postings.json` and `state/js4/notes.jsonl`; use a lock and atomic state replacement |
| S8 | Compare days | Day-1 and day-2 response ID sets and versioned memory views | New, retained, and gone ID lists by board, with source labels | Read evidence and state; write `runs/js4/` diff |
| S9 | Check and publish summary | Check results, diff, action trace | A checked summary or `refused` report with discrepancies | Read trace and saved bodies; write `runs/js4/`; no network or state write |

W-GH watches **Klaviyo and Duolingo**; W-LV watches **Patch My PC**. Both run the same JS3 filter v1. The JSONL notes file is one shared file, not one file per worker. Paths must be resolved and contained by their named roots, as in `GATE.md`; a read path never grants write access. JS4 needs its own file policy because JS2's `Workspace` permits only `js2` output paths.

## 3. Dependencies and executable order

For each day, the graph is:

```text
S0 → S1 or S2 → S3 → S4 → S5 → S6 → S7 → S8 → S9
                         S5 ────────────────────→ S9
```

Day-1 S9 precedes day-2 S2: the seeded baseline must be saved before the live comparison. S8 on day 1 records the baseline; S8 on day 2 produces the two-day diff. S7 must finish for both watchers before S8. Every edge moves forward by step number, plus the day-1-to-day-2 edge, so the graph has no cycle.

A topological order alone would not make two concurrent writes succeed. Both watchers may read version 0; if W-GH commits version 1, W-LV's version-0 proposal is stale. S7 must reject it **without changing memory**, then W-LV must re-read version 1, recompute its operations against that state, and propose once more. A second stale rejection stops the run as `refused`; it is not the same write retried. The state transition and note append occur under one lock so a committed state change cannot be paired with another watcher's note. The implementation must test this interleaving before the live run.

## 4. Evidence on the edges

| Edge | Evidence handed over | Condition a stranger can test | If it fails |
|---|---|---|---|
| S0 → S1/S2 | Selected boards, budget, resolved paths | Exactly the three URLs above; every output path resolves inside `evidence/js4/`, `runs/js4/`, or `state/js4/`; no duplicate URL | Stop `error` before GET |
| S1 → S3 | Saved JS2 body paths and hashes | Each file exists; its SHA-256 matches the recorded hash; the JS2 trace names it as an `ok` response | Stop `incomplete`; do not invent a baseline |
| S2 → S3 | HTTP status, saved bytes, hash, fetch time | Each selected board returned 200, a nonempty provider-shaped list, and the saved file hashes to the trace value | Mark failed board `unknown`; no memory advance |
| S3 → S4 | IDs, source fields, filter fates | IDs are nonempty and unique within a board; number of fates equals number of parsed postings; no `unscorable` posting becomes a supported claim | Stop `refused` for that board |
| S4 → S5 | Claim records | Every proposed fact has board, ID, field path, proposed value, and source excerpt or an explicit `unknown`; the ID occurs in its saved body | Mark claim `unknown` and omit it from memory facts |
| S5 → S6 | Check results | Each stored fact names a passing check and the body hash; contradicted or unknown facts are excluded | Refuse the affected memory proposal |
| S6 → S7 | Expected version and operations | Expected version equals the version read when the proposal was made; each operation is scoped to that watcher's board keys | Reject stale proposal; re-read and recompute once |
| S7 → S8 | Versioned state, rejection log, notes | Versions increase by exactly one per accepted write; rejected write leaves state bytes unchanged; each accepted note parses as one JSON object | Stop `error` or `refused`; do not claim a complete diff |
| S8 → S9 | Per-board ID sets and diff | `new = day2 − day1`, `gone = day1 − day2`, `retained = intersection`; sets partition the observed IDs | Refuse summary |
| S5 → S9 | Source checks and trace | Every consequential claim in the summary is supported or explicitly `unknown`; all summary numbers equal an independent recomputation from the trace and sets | Refuse summary and show mismatches |

## 5. Stops, refusals, and retry rule

| Status | When | Report | Planned exit code |
|---|---|---|---|
| `finished` | All three boards have valid observations; checks pass; approved state writes and summary check finish | Modes, board counts, hashes, versions, diff, check names, state-write flag | 0 |
| `incomplete` | A board fetch, source body, or provider parse fails while the rest can be observed | Actual failure; failed board counts `unknown`, never zero; state unchanged | 10 |
| `budget-exhausted` | The next action would exceed the request or time limit | Limit, used amount, completed and unattempted boards; state unchanged | 11 |
| `error` | Preflight, permission, storage, lock, or trace write fails | Last completed action, error, saved evidence, whether state changed | 12 |
| `refused` | A claim, diff, or summary check contradicts the source, or the second memory proposal is stale | Exact failed check, compared values, and unchanged or partial state version | 13 |

The implementation must write a failure trace when possible. It must never label an `incomplete`, `error`, or `refused` result `finished`. A board HTTP failure gets **no identical retry** in the run; a later run may fetch it again and will be separately dated. A contradicted claim is corrected from the source or left `unknown` after review, not passed through a second copy of the same extractor. A stale write is the only planned second attempt, and it starts from a new state read and a new proposal. If any board fails, no day-level memory update is approved. A summary refusal does not erase an already committed observation; the trace must say exactly which version was written and that sign-off is withheld.

## 6. Budgets and change authority

| Budget | Value | Reason | Who may change it |
|---|---:|---|---|
| Selected boards | 3 per run | The fixed comparison uses the same three boards on both days | I must append a dated plan revision before changing selection |
| Live HTTP requests | At most 4 per run; planned use is 3 | Retains JS2's ceiling and leaves no permission for per-posting GETs | I must revise the plan, allow-list, and tests first |
| HTTP timeout | 8 seconds per request | Matches JS2's bounded fetch | I must revise the plan first |
| Whole run | 45 seconds, including final trace | Matches JS2's production ceiling | I must revise the plan first |
| Finalization reserve | 2 seconds; do not start an 8-second request with under 10 seconds left | Keeps time to report a stop | I must revise the plan first |
| Stale-write recovery | One re-read and new proposal | Makes the two-watcher order runnable without hiding contention | I must revise the plan first |

The seeded replay makes zero HTTP requests. No program, posting text, or reviewer suggestion may silently raise a limit. Test fixtures may inject smaller limits if clearly labeled test-only.

## 7. Claims and planned checks

The evidence matrix will list **every consequential claim actually emitted**. Where a source does not support a claim, the value is `unknown`, not an inference. I will run and save at least the raw-ID liveness check, raw-body new-ID check, source-field location check, and summary-count check. The planted summary mismatch is mandatory.

| Claim | Producer | Independent check | Failure caught | Why the check can fail differently |
|---|---|---|---|---|
| Present at fetch time (“live”) | Memory's prior `live` value or parsed day-2 posting | Recompute the board's raw day-2 ID set; require the ID in that exact 200 response | A remembered posting that disappeared | Current response bytes are separate from yesterday's memory value. It cannot prove the link works later. |
| New relative to day 1 | Memory diff | Recompute set subtraction directly from the two saved raw response bodies | Lost state write or wrong comparison baseline | The two raw bodies do not use the derived memory diff. |
| Location or remote status | Normalized parser / JS3 filter | Look up the original JSON field (`location.name`, `categories.location`, or `workplaceType`) and compare the proposed wording | Lever workplace type omission, field mix-up, remote overclaim | Direct source-field lookup bypasses the normalized location string that produced the claim. |
| Employer's work authorization or sponsorship statement | Text extraction from description | Locate the exact source sentence in `content` or Lever description fields; check negation and scope; otherwise mark `unknown` | “Cannot sponsor” turned into “will sponsor” | The check compares the claim with the source sentence and its negation rather than trusting a keyword hit. It still requires human review for ambiguous wording. |
| Pay, currency, and period | Greenhouse description text or Lever `salaryRange` | Re-read the exact source field and recompute numeric range, currency, and hourly/annual period; otherwise `unknown` | Wrong numbers, wrong posting, or hourly/annual confusion | The check reads the raw source field rather than the summary's extracted number. Greenhouse has no structured pay field in this snapshot. |
| Summary counts | Summary writer | Separate recomputation from saved trace and raw ID sets | A number in prose that differs from evidence | The checker consumes the trace and raw sets, not the summary's intermediate count. A labeled planted summary will change the seeded Klaviyo count from its recorded 149 to 99; the check must refuse it. |

Source-field lookup and a shared parser can share defects, so a passing automated check is not a claim of full independence. For the consequential sponsorship and pay examples, I will also inspect the saved source text and record what I checked by hand or mark them unchecked in sign-off. I will not claim that a keyword match proves visa eligibility, sponsorship availability, or a guaranteed salary.

## 8. Memory and revision rule

JS2's `state/js2/seen_ids.json` has no version and is read-only historical input for JS4. JS4 will start a new `state/js4/postings.json` with a monotonically increasing integer `version`, a `written_at` timestamp, `written_by`, and records keyed `board:id` to prevent cross-board collisions. Each remembered fact carries its value, observation time, source mode (`seeded` or `live`), source path, SHA-256 body hash, source field path where applicable, and check name. Derived status facts cite both compared response hashes.

An accepted write must present `expected_version == current.version`. Under the state lock, the program checks that equality, writes a complete replacement to a temporary file, and atomically renames it. A mismatch is logged and leaves the file unchanged. The watcher re-reads, recomputes its proposed operations, and may try once more. The same rejected bytes are never resubmitted. Writes require `--approve-state-write`; without it the run records an observation and reports `state_updated: false`.

Seeded day 1 will initialize records from the November 10 response and label them `seeded`, not “observed today.” Live day 2 will compare raw ID sets and record `present_at_fetch` for IDs present then and `gone_from_listing` for IDs absent from a valid 200 listing. The two-day report will show memory versions and a per-board diff. One example will show a day-1 record that was present in memory but absent on day 2, if the actual live responses contain one. If they do not, I will use a **separately labeled seeded disappearance fixture**, and I will not present that case as a real closed posting. An absent ID means gone from this board listing; it does not prove the employer closed the role everywhere.

## 9. Two watchers, shared notes, and premortem

W-GH processes the two Greenhouse boards and W-LV processes the Lever board. They see different source data but share the same filter rules and implementation. They are **not independent opinions about a posting**; a common rule bug can affect both. Their concurrency tests shared-state coordination, not model agreement.

**Premortem, written before the JS4 run:** both watchers read memory version 0. W-GH saves its records as version 1. W-LV then overwrites the file using its old version-0 view, losing W-GH's records. I will deliberately schedule that interleaving in a test. The expected result is that W-LV's first write is rejected as stale, version 1's bytes stay intact, W-LV re-reads and proposes against version 1, and the second accepted write becomes version 2 with both boards' keys. If this does not happen, I will stop and revise the design before a live run.

Both watchers append to the single `state/js4/notes.jsonl` while holding the same lock as the memory update. A note is one JSON object with fixed keys and a JSON-escaped string value for any posting title or description excerpt. The program never executes notes as commands or prompts. A planted posting string containing a newline and a fake `gone_from_listing` record must remain inside **one** parsed JSON string and must not create another note or state operation. This is a structural data boundary, not evidence of resistance to every possible prompt injection in a future model-based reader.

## 10. Review — pending

Claude is the planned first reviewer. I will record the actual dated response here, verify each criticism against the plan or source files, and mark it accepted, modified, or rejected with reasons. No review or counterexample is claimed yet.

### Counterexample that changed the plan — pending

This must come from the actual review and change a real decision. I will not prefill it from the design brief or invent a criticism.

## 11. Revisions

No revision yet. If review or later evidence reopens a decision, I will append a dated entry naming the original decision, the counterexample or finding, and the replacement decision. The original v1 text above will remain as written.
