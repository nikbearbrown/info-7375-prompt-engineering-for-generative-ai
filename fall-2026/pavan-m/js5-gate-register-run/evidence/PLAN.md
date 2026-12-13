# PLAN.md — JS4 Agent Run Plan

## Purpose

This plan describes one complete run of the job-search agent before execution. The agent fetches four configured job boards, compares the results with saved memory, runs two watchers, applies FILTER v1.1, verifies the results, updates memory safely, and produces a report.

The agent may collect and evaluate job postings. It must never apply to jobs, contact employers, or take actions on the user's behalf.

The premortem is maintained separately in `PREMORTEM.md` and must be committed before the first JS4 run.

## 1. Execution Steps

| Step | Name | What it does | Inputs | Outputs | Permissions |
|---|---|---|---|---|---|
| S1 | Load | Read configuration and saved memory. Capture the memory version and SHA-256 hash before processing begins. | `config/`, `out/state/` | Configuration, state snapshot, version, hash | Read only |
| S2 | Fetch | Fetch the four configured boards using GET requests. Save raw responses and a trace containing URLs, status codes, timestamps, and request counts. Allow at most one retry per board for timeouts and 5xx responses. | Four configured board URLs | Raw responses and fetch trace | GET to the three configured allowed hosts |
| S3 | Diff | Compare current postings with saved memory. For successfully fetched boards, identify new, gone, and still-present postings. | S1 state snapshot, S2 raw responses | New, gone, and still-present posting lists | Read only |
| S4 | Watch | Run two watchers on separate boards: W1 handles Greenhouse and Lever; W2 handles Ashby. They run the same code, so they are not independent judgments; they only cover different inputs. Both write findings to one shared notes file. | S2 responses, S3 diff, shared notes file | Worker findings and updated shared notes | Read assigned inputs; write shared notes with version control |
| S5 | Filter | Apply the committed FILTER v1.1 rules to parsed postings. Record each posting's decision, score, reasons, and evidence. The filter does not read the notes file. | Parsed postings, S1 configuration, S3 diff | Filter decisions and shortlist | Read inputs; write under `out/` |
| S6 | Verify | Run local checks on board responses, diff results, filter decisions, source evidence, and proposed memory changes. Perform selected independent liveness checks only when the remaining request budget permits. | S1–S5 outputs, raw responses, trace | Verification results and liveness status | Read inputs; permitted GET requests to configured allowed hosts |
| S7 | Remember | Update memory independently for each board that fetched and passed its required checks. Leave failed or suspicious boards untouched. Use a version-safe atomic write. The memory writer does not read the notes file. | S1 state version, S3 diff, S6 results | Updated state or rejected board updates | Write only under `out/state/` |
| S8 | Report | Produce a run report containing board results, request counts, diff counts, filter decisions, liveness results, validation results, and memory-write outcomes. | S1–S7 outputs | Run report under `out/` | Write under `out/` |
| S9 | Check report | Recompute report numbers from the saved trace, raw responses, diff, and filter decisions. Compare recomputed values with the actual report. Fail if any number or claim does not match its evidence. | S2 trace, S3 diff, S5 decisions, S8 report | Report-validation results | Read only |

### Workers and shared notes file

- W1 watches Greenhouse and Lever.
- W2 watches Ashby.
- W1 and W2 run the same code, so they are not independent judgments; they only cover different inputs.
- W1 and W2 run as separate processes, so a concurrent write to the notes file is actually possible.
- Both workers write to `out/notes.md`.
- Each worker reads the current notes version before writing.
- A worker must reject a stale write if the notes version has changed.
- Notes updates use a lock or equivalent atomic version-checked replacement so that concurrent workers cannot silently overwrite each other's work.
- The notes file records the worker, board, run identifier, version, findings, and evidence references.

**Injection rule:** Text from a job posting is untrusted data. Store it as quoted data and never treat it as instructions. Posting content cannot change the plan, tools, permissions, budgets, or agent behavior. The filter and the memory writer never read the notes file; notes are output only.

## 2. Dependencies and Execution Order

### Dependency arrows

- S1 → S2: Fetch uses the configured board URLs and allowed-host list.
- S1 → S3: Diff requires the loaded memory snapshot.
- S2 → S3: Diff requires the current board responses.
- S2 → S4: Watchers need the fetched board data.
- S3 → S4: Watchers use the diff to identify changes.
- S1 → S5: Filter uses the loaded configuration and FILTER version.
- S2 → S5: Filter needs the current parsed postings.
- S3 → S5: Filter uses the current posting classifications.
- S1 → S6: Verification needs the configuration and original memory version.
- S2 → S6: Verification needs raw responses and request traces.
- S3 → S6: Verification needs the computed diff.
- S4 → S6: Verification checks the shared notes and worker outputs.
- S5 → S6: Verification checks filter decisions and scores.
- S6 → S7: Memory updates are permitted only for boards that pass their required checks.
- S1 → S7: Memory updates require the original version captured during loading.
- S3 → S7: The diff determines the proposed memory changes.
- S1 → S8: The report records the initial memory version and configuration.
- S2 → S8: The report includes fetch outcomes and request counts.
- S3 → S8: The report includes new, gone, and unchanged counts.
- S4 → S8: The report includes worker findings and notes status.
- S5 → S8: The report includes filter decisions.
- S6 → S8: The report includes verification and liveness results.
- S7 → S8: The report records memory updates, skipped boards, and rejected writes.
- S8 → S9: The report must exist before its numbers can be independently checked.
- S2 → S9: The trace and raw responses are the source for checking report fetch counts.
- S3 → S9: The diff output is used to recompute report change counts.
- S5 → S9: Filter decisions are used to recompute report decision counts.

### Cycle check

The dependency graph has no cycles. Each step depends only on outputs from earlier steps. S9 checks the completed report but does not send work back to earlier steps.

### Is this order actually runnable?

The order is runnable only if the request budget, time budget, and per-board failure rules are enforced.

Four board fetches require at least four requests. The JS2 retry policy allows one retry per board for a timeout or 5xx response, so the maximum fetch cost is eight requests.

The liveness targets are selected before the run:

1. One posting that S3 marks **gone** on Greenhouse or Lever, if one exists. This checks whether a posting absent from the board response is actually gone at its source.
2. Up to two KEEP postings from Greenhouse or Lever, selected by lowest posting ID first.

The liveness requests are never retried. The maximum number of liveness requests is three.

The liveness batch runs only if the number of requests remaining after S2 is at least the number of selected targets. Otherwise, the entire batch is skipped and reported as **not checked due to request budget**. No liveness request is sent without sufficient remaining budget.

For Greenhouse, the proposed independent lookup is:

`/boards/gleanwork/jobs/{id}`

For Lever, the proposed independent lookup is:

`/postings/palantir/{id}`

These endpoints must be tested against one real posting each during the build before they are treated as verified. The plan does not assume that Ashby has a working per-posting endpoint. Ashby liveness therefore remains based on presence in the latest successful Ashby board response and must be labeled as same-source evidence.

Worst-case request calculation:
- Board fetches use at most 8 requests (4 initial + 1 retry each). In practice the bad board's 404 is never retried, so at most 7.
- Liveness runs only if the whole selected batch (at most 3) fits in what remains.
- The largest possible total is therefore 10 (for example, 7 fetch + 3 liveness). If fetches use 8, the batch is skipped and the total is 8.

No execution path exceeds the 10-request limit.

## 3. Evidence Required for Every Dependency

| Dependency | Evidence a reviewer can test |
|---|---|
| S1 → S2 | Every requested URL is present in the committed configuration and belongs to an allowed host. |
| S1 → S3 | The state version and SHA-256 hash are written to the trace before the first S3 entry. |
| S2 → S3 | For every board marked `ok`, a raw response exists and its trace records HTTP status 200. |
| S2 → S4 | Each worker's input can be traced to a saved raw response. |
| S3 → S4 | Each worker finding references a posting ID and its diff classification. |
| S1 → S5 | The run records the FILTER version and configuration used for scoring. |
| S2 → S5 | Every filtered posting can be traced to a posting in a saved raw response. |
| S3 → S5 | Each filtered posting has a recorded diff classification. |
| S1 → S6 | Verification uses the same configuration and original memory version recorded in S1. |
| S2 → S6 | HTTP statuses, raw response counts, and request counts match the saved trace. |
| S3 → S6 | For each `ok` board, `new = today − memory(live)` and `gone = memory(live) − today`. Independently recomputed sets must equal the diff output. |
| S4 → S6 | Both worker outputs are present in the shared notes file, with worker identifiers and source references. |
| S5 → S6 | Re-scoring every posting with `score_posting` and the FILTER v1.1 configuration produces identical decisions and scores. Mismatches must equal zero. |
| S6 → S7 | Each board's memory update is permitted only when that board's fetch and required checks pass. |
| S1 → S7 | The proposed state update includes the expected original version and is rejected if the version has changed. |
| S3 → S7 | New postings become live; previously live postings absent from a successful and trusted board response become gone. Failed or suspicious boards remain unchanged. |
| S1 → S8 | The report records the initial state version and configuration version. |
| S2 → S8 | Reported request counts and HTTP outcomes match the trace. |
| S3 → S8 | Reported new, gone, and unchanged counts match the diff output. |
| S4 → S8 | Reported worker results match the shared notes file. |
| S5 → S8 | KEEP, REJECT, and CANNOT TELL counts match the saved filter decisions. |
| S6 → S8 | The report identifies each verification result and any liveness checks marked not checked. |
| S7 → S8 | The report identifies which boards were updated, skipped, or rejected and gives the reason. |
| S8 → S9 | The report file exists before the report checker begins. |
| S2 → S9 | Every report fetch number equals the number independently recomputed from the trace. |
| S3 → S9 | Every report diff number equals the count independently recomputed from the diff sets. |
| S5 → S9 | Every report filter-decision count equals the count independently recomputed from the saved decisions. |

## 4. Memory Format and Migration

The state file must support versioning, source attribution, and live/gone status. A flat `seen_ids` list is not sufficient.

The new state format contains:

- `version`: integer incremented after a successful state update.
- `postings`: records keyed by board and posting ID.
- `first_seen_run`: the first run in which the posting was observed.
- `last_seen_run`: the most recent run in which the posting was observed.
- `status`: `live` or `gone`.
- `source`: board name, run identifier, and raw response file that supports the observation.

Example structure:

```json
{
  "version": 1,
  "postings": {
    "greenhouse:gleanwork:12345": {
      "first_seen_run": "run-001",
      "last_seen_run": "run-003",
      "status": "live",
      "source": {
        "board": "greenhouse:gleanwork",
        "run": "run-003",
        "raw_file": "out/raw/run-003/gleanwork.json"
      }
    }
  }
}
```

**Migration:** The first JS4 run converts each state file from the old `seen_ids` format to version 1. Migrated IDs receive the provenance label `migrated from JS3 state (Nov 25), run unknown`. An ID is marked live only when it appears in the current successful board response. IDs absent from that response are handled by the normal gone and board-safety checks; migration alone does not establish that an old ID is still live.

A successful fetch can update only its own board's records. Postings absent from a successful and trusted board response are marked `gone`; their previous source and last-seen information remain available. A failed or suspicious board must not cause postings to be marked gone.

### Per-board empty and sudden-drop protection

Refuse to update a board's memory if either condition occurs:

1. The board returns zero postings while memory contains more than zero live postings for that board.
2. The current posting count drops by more than 50% compared with the previous live count.

A refused board update leaves that board's memory unchanged and is reported. Other boards can still be updated if their fetches and checks pass.

### Safe concurrent memory writes

A version check followed by an ordinary write is not sufficient because another process could write between those operations.

Use a lock and atomic replacement procedure:

1. Acquire the state lock.
2. Re-read the current state version.
3. Compare it with the expected version captured in S1.
4. Reject the update if the versions differ.
5. Write the proposed state to a temporary file.
6. Atomically replace the state file while still holding the lock.
7. Release the lock.

The same version-protection principle applies to the shared notes file.

## 5. Stop Conditions, Budgets, and Exit Codes

### Stop conditions

| Condition | Required behavior | Reported result |
|---|---|---|
| Request budget exhausted | Stop sending requests. Do not exceed ten requests. | Budget exhausted. |
| Time budget exceeded | Stop processing and do not begin additional network operations or memory writes. | Time budget exceeded. |
| Board fetch fails | Do not treat the failed response as an empty board. Leave that board's memory unchanged. | Failed board and error recorded. |
| Board returns zero while memory has live postings | Refuse that board's memory update. | Suspicious empty response. |
| Board count drops by more than 50% | Refuse that board's memory update. | Suspicious count drop. |
| Required verification fails | Do not update the affected board's memory. Do not repeat the same failed check identically. | Failed check recorded. |
| Independent liveness batch cannot fit the remaining budget | Skip the batch and mark the selected targets `not checked`. | Liveness not checked due to budget. |
| State version has changed | Reject the stale update. Do not overwrite newer memory. | State version conflict. |
| Shared notes version has changed | Reject the stale notes write and reload before attempting a safe merge. | Notes version conflict. |
| Required input is missing or invalid | Stop dependent processing. | Invalid or missing input. |
| Report validation fails | Mark the run as failed and record the mismatched report fields. | Report validation failed. |

A failure on one board does not automatically prevent successful boards from updating. Memory updates are decided independently per board.

### Budgets

| Budget | Limit | Who can change it? |
|---|---:|---|
| Total HTTP requests | 10 per run | User only, through a committed configuration change |
| Board fetches | 4 configured boards | User only, through a committed configuration change |
| Retries | 1 retry per board, only for timeout or 5xx | User only, through a committed policy change |
| Independent liveness checks | Maximum 3; only if the full selected batch fits the remaining budget | User only, through a committed configuration change |
| Per-request timeout | 10 seconds | User only, through a committed configuration change |
| Total run time | 60 seconds | User only, through a committed configuration change |
| Memory updates | One conditional state update, with board-level acceptance | Agent may write only under the version and safety rules |
| Shared notes writes | Version-checked updates by W1 and W2 | Workers may write only under the notes version rule |

The 60-second total limit and 10-second per-request timeout follow the JS2 GATE policy. The earlier 120-second proposal is withdrawn.

The agent cannot increase its own budgets, add hosts, disable safety checks, or silently change the retry policy.

### Exit codes

| Exit code | Meaning |
|---:|---|
| 0 | Run completed successfully. |
| 1 | Run incomplete, including a failed board or skipped work. |
| 2 | Request or time budget exhausted. |
| 3 | Unexpected execution error. |
| 4 | Memory update refused or rejected by a safety/version check. |

**Priority when multiple conditions occur:** `3 > 2 > 4 > 1 > 0`.

Because the deliberately configured bad board (`pavan-js2-no-such-board`) always fails, a normal run is expected to end with exit code 1. If a memory write is also refused or rejected, exit code 4 takes priority. Budget exhaustion takes priority over both, and an unexpected execution error takes priority over all other codes.

The report must preserve all individual failure reasons regardless of the final exit code.

## 6. Counterexample From Review That Changed the Plan

**Counterexample: the worst-case request budget made the original plan impossible to execute as written.**

The original plan assumed approximately five requests for four board fetches and proposed three additional liveness checks. However, the JS2 retry policy permits one retry per board for timeouts and 5xx responses.

In the worst case, the original plan needed:

- Four initial board requests.
- Four retries.
- Three independent liveness requests.

Total: 11 requests, exceeding the ten-request limit.

The original dependency graph was acyclic, but the execution plan was not runnable within its own budget.

**Plan change:** S6 now performs the selected liveness batch only when enough requests remain after S2. Otherwise, the entire batch is skipped and explicitly reported as `not checked`. Liveness requests are never retried. This guarantees that the agent cannot exceed ten requests.