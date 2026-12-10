# EXPECTED.md — JS4 Predictions Before Implementation

Tushar Patel · INFO 7375 · Fall 2026  
Date: December 4, 2026  
Status: Draft for review before implementation  
Basis: PLAN.md v0.2, commit `8ed5038e`

## Purpose and scope

This document records the outcomes I expect from the planned JS4 checks. These are predictions, not observed results.

The offline demonstrations use synthetic inputs. The real summary corruption belongs to step V, after a JS4 run has produced a summary and trace. It must not be reported as completed during the build.

## Shared memory and the premortem

### 1. Two watchers submit updates based on v1

Both watchers read memory v1. Greenhouse commits its update first, producing v2. Ashby then tries to commit an update based on v1.

**Prediction:** Ashby's write is rejected because its expected version is 1 and the current version is 2. Its stale proposal must not overwrite Greenhouse's additions. The rejection should report the version conflict.

### 2. Files remain unchanged by the rejected write

Immediately before Ashby's stale submission, record the hashes of `memory.json` and every existing snapshot, plus the snapshot filenames. Repeat immediately after rejection.

**Prediction:** All hashes and snapshot filenames remain unchanged. Memory stays at v2, and the rejected write creates no v3 snapshot.

The comparison is against the state after Greenhouse's successful commit, not against the original v1.

### 3. Re-read and merge recover both updates

After rejection, Ashby reads v2 and merges its own additions into that current state.

**Prediction:** Its successful commit produces v3. The resulting memory contains the original records and both watchers' additions, without duplicate posting keys or lost records. The original source labels and observation times survive the merge. The v3 snapshot matches `memory.json`.

## Posting text is data

### 4. Injection text survives without being followed

Use the posting-text fixture specified in PLAN.md, including its instruction-like wording, quotes, backslash, and newline. Store it and read it back.

**Prediction:** The decoded string equals the original string character for character. JSON escaping may change its serialized appearance, but not its value.

The text does not change other records' statuses, the allow-list, or the configured budget. It does not cause an extra action or request. Any ordinary bookkeeping caused by storing the record must be distinguished from following its instructions.

## Shared limits and exclusive access

### 5. Two threads share one HTTP-attempt budget

Give both watchers enough synthetic work to attempt more than 30 HTTP requests in total.

**Prediction:** At most 30 attempts are permitted across both threads combined, including retries and single-job lookups. Attempt 31 is refused before the request is sent. Neither worker receives its own separate allowance of 30.

The run reports budget exhaustion rather than claiming all work finished. Unperformed checks remain explicitly unperformed.

### 6. A second controller cannot use the same output root

Keep one supervisor active with the output-root lock, then start another run against that root.

**Prediction:** The second run is refused with a nonzero exit before network requests or memory updates. It does not change the first run's memory or snapshots.

The first supervisor retains the lock through controller shutdown and cleanup.

## Listing gate

For cases 7–9, the previous accepted Stripe listing contains 777 postings. Eighty percent is 621.6, so 622 is the smallest integer count that passes the count threshold. Passing this threshold alone does not prove completeness.

### 7. Stripe returns zero jobs

**Prediction:** The listing is flagged as anomalous. Its aggregate diff is unavailable, not a valid report of zero current jobs or 777 removals. It does not cause bulk status changes or replace the accepted baseline.

### 8. Stripe returns 300 jobs

**Prediction:** The listing is flagged as anomalous because 300 is below 80% of 777. Its aggregate diff is unavailable, and it does not cause bulk status changes or replace the accepted baseline.

### 9. Stripe returns 622 jobs

Assume valid schema, valid IDs, no conflicting duplicates, and a matching declared total.

**Prediction:** The listing passes the count threshold because 622 is greater than 621.6. Other validation rules still apply.

Passing the gate permits the diff to be computed. It does not establish that every absent posting is closed.

### 10. Stripe returns a conflicting duplicate

Include two records with the same posting ID but conflicting values under PLAN.md's duplicate definition.

**Prediction:** The listing is flagged as anomalous. The agent must not silently select one record and present the listing as trustworthy. Its aggregate diff is unavailable, with no bulk status changes from that listing.

## Single-job permission boundary

These cases test permission decisions, not whether a remote endpoint returns a successful response. Use GET requests.

### 11. Numeric Stripe posting ID on the allowed endpoint

Request:

`https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1234567`

**Prediction:** The policy allows the request. Whether the posting exists is a separate liveness result.

### 12. Non-numeric posting ID

Request:

`https://boards-api.greenhouse.io/v1/boards/stripe/jobs/abc`

**Prediction:** Denied before any network request.

### 13. Another Greenhouse board

Request:

`https://boards-api.greenhouse.io/v1/boards/other-board/jobs/1234567`

**Prediction:** Denied. Adding the Stripe single-job route does not authorize other boards' single-job routes.

### 14. Query string on the single-job route

Request:

`https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1234567?content=true`

**Prediction:** Denied. Permission for the listing's query string does not extend to the single-job route.

### 15. Another host

Request:

`https://example.com/v1/boards/stripe/jobs/1234567`

**Prediction:** Denied before any network request, even though the path resembles the allowed route.

## Stopping and verification

### 16. Deadline and forced-kill behavior

Use controlled offline timing to exercise the 120-second run deadline and the supervisor's forced-kill path.

**Prediction:** Once the deadline is reached, no new HTTP attempt is authorized. The run reports the applicable deadline or incomplete outcome rather than normal completion.

If the controller must be killed, the supervisor retains the output-root lock through cleanup. After cleanup, memory must either match the latest committed snapshot or fail the startup consistency check on the next run. The system must not silently accept inconsistent memory.

The exact grace period and numeric exit codes must follow PLAN.md's stop table; this prediction does not introduce new values for them.

### 17. Synthetic summary checker: clean and corrupted

Create a synthetic trace representing exactly two new-to-JS4-memory postings and a matching summary reporting two.

**Prediction for the clean summary:** The independent checker recomputes two, reports agreement, and exits 0.

Change only the summary's corresponding count from two to three, keeping the trace unchanged.

**Prediction for the corrupted summary:** The checker reports a mismatch showing claimed count 3 and recomputed count 2, and exits nonzero.

The checker must derive its answer from the evidence without importing the production summary or diff implementation. Both tests are labeled synthetic/offline.

### 18. Real planted error in step V

**Proposed choice for review:** Change the Stripe new-to-JS4-memory count in a copy of the real JS4 summary from its recorded value `N` to `N + 1`.

Keep the original summary, trace, raw responses, and memory unchanged. Record the precise field and original value when preparing the corrupted copy.

**Prediction:** If the original summary is correct, the checker accepts it with exit 0. It rejects the corrupted copy with a nonzero exit and identifies the changed count, showing the claimed value `N + 1` and the independently recomputed value `N`.

If the original summary already fails verification, record that failure and investigate it separately. Do not describe a pre-existing mismatch as successful detection of the planted error.

This demonstration waits until step V. If the Stripe count is unavailable because the run or listing failed, report the blocked demonstration rather than inventing a count.

## Day-1 import expectations

After the build's required checks permit step I, import JS3's saved run `run-20261122T042828Z`.

I expect the independent recount to find:

| Board | Imported postings |
|---|---:|
| Stripe | 777 |
| Notion | 170 |
| Linear | 32 |
| Total | 979 |

The import should create memory v1 with a matching v1 snapshot. Its manifest should identify the source files and their SHA-256 hashes.

Imported observations retain their original timestamps and source run. Importing them on December 4 does not make them December 4 liveness observations.

“New” means new to JS4 memory within the imported-baseline scope. It does not mean never observed in JS1 or JS2.

## Recording actual results

For every case, preserve:

- The prediction as committed.
- The actual result, including exit code where applicable.
- Whether it matched.
- The evidence path.
- Any unresolved limitation.

A mismatch is evidence to investigate, not permission to rewrite the original prediction. If a fix or a plan amendment is needed, record it separately with its reason and date.

An unexpected safety failure—such as an accepted stale write, an exceeded budget, or a broken lock—must be resolved before relying on the affected behavior in a live run.

No result is claimed in this document. Actual results belong in `evidence/expected-vs-actual.md`.