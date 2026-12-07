# PLAN.md — Job-Search Agent 4
Version: 0.5
Written by Sreevarshan Sathiyamurthy, with drafting assistance from Claude in a separate conversation, 2026-11-30, before any code. (Drafting credit added in v0.5; v0.1–v0.4 said only "Written by Sreevarshan Sathiyamurthy".)
Reviewed by: Claude Code (first reviewer), 2026-11-30. Review findings and their status are in Section 6.

## 1. Steps, inputs, outputs, permissions

| Step | Name | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| 1 | Load filter results and URLs | eng_job_3/output/filter_results.json; JS2 raw files in "eng_job 2/output/raw/" (databricks, stripe, spotify). Since v0.5, read from the bundled copies in inputs/ (1e) | 47 passed postings in memory, each with company, id, title, and URL | Read only. No writes. |
| 2 | Liveness check | 47 postings from Step 1 | eng_job_4/output/liveness_results.json: each posting marked live, gone, or error | HTTP GET only, to the ATS API hosts in Section 1a. No login, no apply. Write liveness_results.json only. |
| 3 | Build versioned memory | liveness_results.json + previous memory.json (if exists) | memory.json v2 (or v1 if first run) | Write to eng_job_4/output/memory.json only. Reject stale writes. |
| 4 | Run two workers | filter_results.json, memory.json | notes.json with entries from both workers; summary.json (the agent's claims about the run); trace.jsonl (one line per action taken) | Write to eng_job_4/output/notes.json, summary.json, trace.jsonl only. Each worker appends its notes to notes.json while holding an exclusive lock on notes.json.lock. Workers treat posting text as data, not instructions. |
| 5 | Verify claims | notes.json, summary.json, trace.jsonl, liveness_results.json | summary_with_error.json (a copy of summary.json with one planted error, labelled PLANTED_ERROR); verification_report.md | Read the inputs. Write eng_job_4/output/summary_with_error.json and verification_report.md only. Never modify summary.json. At least one planted-error check. |
| 6 | Write run report | All outputs above | run_report.md | Write to eng_job_4/output/ only. |

### 1a. Where URLs come from

filter_results.json has no URL field. Its records hold only id, title, passed, reason, matched_words, description_available, and topic_evidence. Step 1 joins each passed posting by id to the JS2 raw file for its company:

| Company | ATS | ID format | Posting URL field in raw file | Liveness endpoint |
|---|---|---|---|---|
| databricks | Greenhouse | integer | absolute_url (points to databricks.com) | https://boards-api.greenhouse.io/v1/boards/databricks/jobs/{id} |
| stripe | Greenhouse | integer | absolute_url (points to stripe.com) | https://boards-api.greenhouse.io/v1/boards/stripe/jobs/{id} |
| spotify | Lever | UUID | hostedUrl (jobs.lever.co) | https://api.lever.co/v0/postings/spotify/{id} |

Liveness uses the ATS API endpoint, not absolute_url. A company careers page can return 200 for a job that has been removed, so a 200 from absolute_url would not prove the job is live. On the API, 200 = live, 404 = gone, anything else = error. Board names are assumed from the raw filenames and must be confirmed by the first request.

If a passed id is not found in its raw file, Step 1 reports url_missing for that posting and leaves it out of Step 2.

### 1b. Memory version rule (Step 3)

The current memory version is whatever is in output/memory.json; nothing else stores it. Each run reads memory.json first and passes the version it read as expected_version. If memory.json does not exist, it passes no version and gets version 1. Any mismatch raises StaleWriteError and writes nothing.

### 1c. Claims Step 5 checks

a–c are cross_checks: the expected value is recomputed from liveness_results.json, not from the code that wrote summary.json. d–e are trace_checks: the claim is compared with trace.jsonl, the run's own record. A trace check catches a summary that disagrees with its trace, not a bug that corrupts both. (v0.4 called all four cross_checks; d was relabelled and e added in v0.5.)
- a. live_count equals the number of live entries in liveness_results.json
- b. every top_5_by_score posting is live in liveness_results.json with the same board, id and title
- c. gone_count equals the number of gone entries in liveness_results.json
- d. trace.jsonl has at least one action, including the write_summary action for this run_label
- e. live_count equals live_postings in the trace's load action (added in v0.5)

### 1d. Demonstrations (not part of the six-step chain)

| Script | What it shows | Writes |
|---|---|---|
| js4/run_2.py | A second run for the two-day diff. Run 2 reuses run_1's saved liveness results, labelled SEEDED; it is not a real second day. One gone posting is changed to live in a separate PLANTED copy to show the diff detecting a change. The planted copy is never written to memory.json. | output/memory.json (version 2, seeded), output/memory_v2.json (copy of version 2), output/run_2_diff.md |
| js4/stale_write_demo.py | A write with the wrong expected_version is rejected | output/stale_write_demo.txt |
| js4/fresh_not_true.py (added in v0.5) | Fresh is not true: a HISTORICAL SEEDED STATE derived from JS2's saved 2026-11-06 responses, diffed against memory version 1. It has no version number, is not written by write_memory, and does not modify memory_v1.json or memory_v2.json. | output/fresh_not_true/seeded_state_2026-11-06.json, output/fresh_not_true/FRESH_NOT_TRUE.md |
| js4/trigger_premortem.py | The failure predicted in output/PREMORTEM.md, triggered on purpose with the lock removed | output/premortem_result.txt; notes files only in a temporary folder |

### 1e. Bundled inputs (added in v0.5)

Before v0.5, Step 1 and the workers read eng_job_3 and "eng_job 2" directly, so a clean copy of eng_job_4 could not run on its own. From v0.5 they read inputs/, which holds the smallest part of each original that JS4 uses: the 47 passed rows of filter_results.json, the 47 matching records of each JS2 raw file (unchanged, original file names), the n/board/id/title of each shortlist posting, and an unchanged copy of the JS3 scorer. js4/bundle_inputs.py builds inputs/ from the originals, which it only reads. `python3 -m js4.bundle_inputs --check` re-derives every file and compares it byte for byte. inputs/MANIFEST.json lists each original's size and sha256.

## 2. Dependencies

Step 1 → Step 2 → Step 3 → Step 4 → Step 5 → Step 6

This is a linear chain with no cycles. Each step needs a file the step before it writes, so the order is forced, not just allowed.

Runnable check: Step 1 requires filter_results.json from eng_job_3 (exists, 607,067 bytes, 47 postings with passed = true: databricks 14, stripe 19, spotify 14) and the three JS2 raw files (exist). Step 2 requires live network access to boards-api.greenhouse.io and api.lever.co. Step 3 requires Step 2's output. Step 4 requires Step 3's output. Step 5 requires notes.json, summary.json, and trace.jsonl from Step 4. Step 6 requires all prior outputs.

## 3. Evidence on the edges

| Edge | What must pass | Condition a stranger could test |
|---|---|---|
| Step 1 → Step 2 | One URL per passed posting | 47 postings loaded; each has a URL starting with https://, or is listed as url_missing |
| Step 2 → Step 3 | Liveness result for every posting | liveness_results.json has one entry per posting from Step 1, each with status field set to live, gone, or error |
| Step 3 → Step 4 | Versioned memory accepted | memory.json has a version field greater than 0; write was not rejected |
| Step 4 → Step 5 | Notes from both workers, plus the claims to check | notes.json has at least one entry from worker_a and one from worker_b; summary.json and trace.jsonl exist and are not empty |
| Step 5 → Step 6 | At least one planted-error check ran | verification_report.md contains a row marked planted_error with result caught or missed |

## 4. Stop conditions and refusal paths

The agent stops and reports without continuing if:
- filter_results.json or a JS2 raw file is missing or unreadable (Step 1 fails): report missing_input, stop.
- All liveness checks return error (Step 2 fails completely): report all_checks_failed, stop.
- The 120-second run-time budget in Section 5 runs out: report time_limit_reached, mark every unchecked posting as unchecked (not live), stop. (The 100-request budget is reported the same way, as request_budget_reached.)
- Memory write is rejected due to stale version (Step 3): report stale_write_rejected, do not overwrite, stop.
- notes.json already exists with content from a previous run (Step 4): report notes_conflict, stop unless --overwrite flag is set.
- summary.json or trace.jsonl is missing after Step 4: report nothing_to_verify, stop before Step 5.
- The same posting id appears more than once in filter_results.json for one company, or in one JS2 raw file (Step 1): report duplicate_id, stop. Does not continue.

The agent skips a single posting and continues with the rest (not a full stop) if:
- title_mismatch: the posting's id is found in the JS2 raw file, but the raw title differs from the title in filter_results.json (Step 1). The agent skips that posting, logs the mismatch, and continues with the rest.

Retries: on HTTP error or timeout, the agent waits 2 seconds and retries once. The retry is a second attempt at the same URL after a wait, not an immediate repeat. If the retry also fails, the posting is marked error, not live.

## 5. Budgets

| Resource | Limit | Who can change |
|---|---|---|
| HTTP requests | 100 per run (47 postings × at most 2 attempts = 94) | Me only, by editing PLAN.md and committing before the run |
| Retry attempts | 1 per URL | Me only |
| Per-request timeout | 5 seconds | Me only |
| Run time | 120 seconds | Me only |
| Write destinations | eng_job_4/output/ only | Me only |

Worst case is every request timing out and being retried: 47 × (5 + 2 + 5) = 564 seconds, which is over the 120-second budget. Normal runs should finish in well under that. If the budget runs out, the time_limit_reached stop in Section 4 applies, so the agent never reports a posting as live without checking it.

## 6. Review findings

Reviewer: Claude Code, 2026-11-30. Each finding gives the criticism, how to check it, and the fix.

1. **Step 5 had no source for what it verifies.** Step 5's input was "agent summary + trace," but no step produced a summary or a trace. Check: in v0.1, look at the Outputs column for Steps 1–4; neither appears. Fix: Step 4 now writes summary.json and trace.jsonl, and Step 5 lists them with notes.json as inputs.

2. **Step 4 must come before Step 5.** Step 5 verifies claims about the workers' notes, so the notes must exist first. With Step 5 before Step 4, the run would not crash. It would check an incomplete summary and pass it, which is worse than crashing. An acyclicity check would not catch this, because both orders are acyclic. What catches it is finding 1: once Step 5 lists notes.json as an input, Step 5 before Step 4 cannot run. In v0.1 this ordering was described as a fix from an earlier draft. That earlier draft is not on record, so this version records it as a dependency check, not as a past correction.

3. **filter_results.json has no URLs.** v0.1 made Step 1 the source of URLs and tested for "https://" in the file. The file has no URL field, so that test would fail. Check: open the file; records hold id and title but no URL. Fix: Step 1 joins by id to the JS2 raw files (Section 1a).

4. **A 200 from the posting URL does not prove a job is live.** The Greenhouse absolute_url values point to databricks.com and stripe.com careers pages, which can load normally after a job is removed. Fix: liveness uses the Greenhouse and Lever APIs, where a removed job returns 404 (Section 1a).

5. **"Read only" steps that write files.** Steps 2 and 5 were marked read only but each writes an output file. Fix: their permissions now name the one file each may write.

6. **The run-time budget could not be met in the worst case, and the plan did not say what happens then.** Fix: added a per-request timeout, the worst-case arithmetic, and a budget_exceeded stop (Sections 4 and 5).

Status at v0.2 (30f8e01): proposed by the reviewer; author verification pending. Updated in v0.5: all six findings were verified by the author on 2026-11-30 (6a, commit 61c900d).

### 6a. Author verification (Sreevarshan Sathiyamurthy, 2026-11-30)

Checks I ran myself by comparing v0.1 (cc04f2d) with v0.2 (30f8e01):

| Finding | What I checked | Result |
|---|---|---|
| 1 | v0.1 Steps 1–4 Outputs column vs v0.2 | Confirmed. Step 4 now produces summary.json and trace.jsonl; neither existed in v0.1. |
| 2 | Order of Steps 4 and 5 | Confirmed. Step 4 must run before Step 5 because Step 5 verifies Step 4's output. |
| 3 | `grep -c "https://"` on eng_job_3/output/filter_results.json | Confirmed. Result was 0, so URLs must come from the JS2 raw files. |
| 4 | v0.2 Step 2 and Section 1a | Confirmed that liveness uses the ATS API, not company careers pages. I asked the reviewer to confirm the exact hosts and endpoints (see 6b). |
| 5 | v0.1 Step 2 permissions vs outputs | Confirmed. Step 2 was marked read only but wrote liveness_results.json; v0.2 corrects it. I checked Step 2 only, not Step 5. |
| 6 | Timeout arithmetic | Confirmed. 47 × 12 = 564 seconds, over the 120-second budget. |

### 6b. Additional checks by the reviewer (Claude Code, 2026-11-30)

These were run offline, with no network requests. They are the reviewer's checks, not the author's.

| Check | Method | Result |
|---|---|---|
| Passed postings per company | Count passed = true in filter_results.json | databricks 14, stripe 19, spotify 14; total 47 |
| Every passed id exists in its JS2 raw file | Join by id (as string) | 47 of 47 found; 0 missing |
| Duplicate ids | Count ids in filter_results.json and in each raw file | 0 duplicates in either |
| Titles agree after join | Filter title vs raw title (Greenhouse) or text (Lever) | 47 of 47 identical |
| URL hosts of passed postings | Host of absolute_url / hostedUrl | databricks.com 14, stripe.com 19, jobs.lever.co 14; all https |
| API hosts and board names | Read eng_job 2/js2/fetch.py lines 22–23 and the raw filenames | JS2 fetched from https://boards-api.greenhouse.io/v1/boards/{token}/jobs and https://api.lever.co/v0/postings/{token}?mode=json, with tokens databricks, stripe (Greenhouse) and spotify (Lever) |

Permitted hosts for Step 2, exactly: `boards-api.greenhouse.io` and `api.lever.co`, over https only. No other host may be contacted.

Permitted endpoints for Step 2:
- `https://boards-api.greenhouse.io/v1/boards/databricks/jobs/{id}`
- `https://boards-api.greenhouse.io/v1/boards/stripe/jobs/{id}`
- `https://api.lever.co/v0/postings/spotify/{id}`

Not yet confirmed: JS2 only used the list endpoints. The single-job endpoints above, and the claim that they return 404 for a removed job, have not been tested, because Phase 1 makes no network requests. Step 2 must confirm both on its first request, before it trusts any live or gone result.

Status: findings 1–6 verified by the author (6a). Endpoint behaviour for Step 2 is still open (6b). Updated in v0.5: closed for run_1 by 6c.

### 6c. One-off confirmation of "gone" results (approved by the author, 2026-11-30)

The first live Step 2 run (2026-11-30T16:59:42Z) returned 35 live and 12 gone. To check that 404 means "removed" rather than "wrong address", the author approved three extra read-only requests, outside Step 2's normal endpoints, to the same two hosts:
- `https://boards-api.greenhouse.io/v1/boards/databricks/jobs`
- `https://boards-api.greenhouse.io/v1/boards/stripe/jobs`
- `https://api.lever.co/v0/postings/spotify?mode=json`

These are the same list endpoints JS2 used. Test: every posting marked gone must be absent from its company's current list, and every posting marked live must be present. This is a one-off verification, not part of Step 2, and it counts against nothing in Section 5.

Result (reviewer, 2026-11-30, about 5 minutes after the Step 2 run; the board lists were fetched at 17:04:49Z, Step 2 ran 16:59:42–16:59:55Z. Corrected in v0.5; earlier versions said "about 1 minute"): all three lists returned HTTP 200 (databricks 889 jobs, stripe 769, spotify 101). All 47 postings agree: the 35 marked live are all in their lists, and the 12 marked gone are all absent. For these boards, a 404 from the single-job endpoint matched removal from the board. The 6b open item is closed for this run.

## 7. Version history

| Version | Date | Changes |
|---|---|---|
| 0.1 | 2026-11-30 | Initial version, written before any code |
| 0.2 | 2026-11-30 | Review findings 1–6 applied: URL source and liveness endpoints (1a), Step 4 outputs summary and trace, Step 5 inputs, write permissions, timeout and budget_exceeded stop, review record rewritten |
| 0.2 | 2026-11-30 | Author verification recorded (6a); reviewer's offline checks and exact Step 2 hosts and endpoints added (6b). No plan steps changed. |
| 0.3 | 2026-11-30 | Added duplicate_id stop condition and title_mismatch skip condition found during Phase 1 build. |
| 0.4 | 2026-11-30 | Step 5 may write summary_with_error.json (1, Step 5); memory version rule (1b); claims a–d that Step 5 checks (1c); demonstration scripts and their outputs (1d); Step 4 workers append to notes.json under a lock. Written before the Step 6–9 code. |
| 0.5 | 2026-12-01 | After the author's audit of the submitted zip: bundled inputs so the project runs on its own (1e, Step 1); trace check e and d relabelled trace_check (1c); fresh-is-not-true seeded-state demonstration (1d); drafting credit for Claude in the header; outdated status lines in 6 and 6b annotated; 6c timing corrected from about 1 minute to about 5 minutes. No step, budget or stop condition changed. |
