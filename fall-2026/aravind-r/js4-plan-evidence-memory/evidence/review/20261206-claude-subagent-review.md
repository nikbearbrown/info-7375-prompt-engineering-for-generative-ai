# Review of PLAN.md / plan.json v1.0.0 by a Claude subagent, received 2026-12-06

Reviewer: a fresh general-purpose Claude Code subagent (Claude Opus 5.5) launched from the session that wrote the plan. It received only the file paths (PLAN.md, plan.json, budget.json, config/, src/plan-check.mjs, src/edges.mjs, src/policy.mjs, evidence/plan-check/) and the review prompt, word for word. It did not receive the author's reasoning. Plan at commit de620223. The text below is its reply, unedited. Its criticisms are not yet verified by Aravind.

---

Review of plan.json v1.0.0 / PLAN.md (2026-12-06). Counterexamples are ranked by how likely they are to happen on a real run.

1. **Liveness requests are refused on every run (criteria 1, 3, 5).** Step `verify_liveness` (plan.json:92) fetches single postings by id. But `ROUTES` in src/policy.mjs:29-32 only allows the listing paths (`/v1/boards/TOKEN/jobs` and `/v0/postings/TOKEN`), so `checkRequest` denies `/v1/boards/stripe/jobs/123` with "path not on the allow-list". plan-check only compares hosts (plan-check.mjs:112), so it misses this. PLAN gives two rules for this case that contradict each other: row 100 says "path outside the routes… that board's later steps do not run", while row 105 says "degrades to… is the id in today's listing?". The fallback is also unsafe. `E_liveness` accepts `gone` with `reason "absent"` and no HTTP status (edges.mjs:176), so the fallback can write `gone` into memory. Row 105 says "An unconfirmed result never sets live or gone".

2. **The policy limits don't match budget.json (criteria 4, 3).** `LIMITS.requests` is 8 (policy.mjs:19), and `createNetSession` throws if `maxRequests` is above 8 (policy.mjs:140). Passing `max_http_requests: 12` crashes before any fetch, and no row in §4 covers that crash. If 8 is passed instead, the plan-check worst case of 10 (evidence/plan-check) goes over it. `retriesPerBoard: 1` (policy.mjs:22, 186-192) re-sends the identical GET after a 5xx or timeout. That breaks row 104 ("no retry") and `max_retries: 0`. Retries also count as requests, but plan-check's worst case leaves them out. PLAN.md:130 admits the policy is still hard-coded, but the plan-check output does not show it.

3. **A failed listing fetch turns into "removed" (criteria 2, 5).** Suppose `lv-spotify` returns a 429. Row 104 says its postings are "not marked removed". But `E_diff` (PLAN.md:84, edges.mjs:157) recomputes `removed = remembered live ids − listing ids` with no per-board scope. A correct diff that leaves Spotify out fails the edge, and a wrong diff that marks every Spotify id removed passes. Those ids then go to `verify_liveness` "removed ids first", and through finding 1 they become `gone`.

4. **There is no `claude -p` timeout (criterion 3).** Row 110 says that on wall time the run "stops after the step in progress". `extract_claims` (plan.json:78) has no per-call timeout, so a hung call never finishes that step.

5. **The summary-mismatch path is unreachable (criterion 3).** Row 103 says that when any edge fails, its consumer does not run. `report` is the consumer of `E_summary_checked`, so on a mismatch REPORT.md is never written. Row 111 promises a report with the summary withheld and exit 13; under row 103 the run exits 10 with no report.

6. **Edges that a bad output can pass (criterion 2).**
   - `E_normalized` (PLAN.md:82) trusts the `nullIdSkipped` that `normalize` reports about itself. Drop 5 postings, report 5 skipped, and the edge passes.
   - `E_normalized` also compares against one `rawSha256`, but `postings.json` holds both boards. So the condition is undefined for two boards.
   - `E_raw_listing` skips the hash check when the trace has no sha (edges.mjs:78, `expected !== undefined`).
   - `E_verdicts` takes any integer `offset` without checking that the quote is actually there (edges.mjs:195).
   - `E_claims` passes `claims: []`, a silent pass when 6 postings were shortlisted.

7. **The STALE_WRITE retry trusts unverified state (criterion 5).** Row 109 says "re-reads the newer memory, merges" but does not re-run `E_memory_read`. If the other watcher wrote corrupt memory, the merge gets a fresh valid `content_hash`, so `E_commit` (PLAN.md:88) passes it.

8. **Seeded runs write the shared memory (criterion 5).** A SEEDED run (step 3) commits to the real `state/memory.json` (plan.json:109). An old seed file diffs against current memory and marks live postings removed. Through finding 1 they then become `gone`.

9. **Nothing stops a step from writing protected files at run time (criterion 4).** plan-check only checks the writes declared in plan.json. `createFilePolicy` allows writes only under `out/` (policy.mjs:241, 268), which is not `evidence/runs/` or `state/`. So the JS4 tools must write around the policy, and nothing at run time stops one from writing `budget.json`. PLAN.md:130 admits the run-time guard is still to be built.

10. **A commit failure leaves state behind (criterion 5).** `commit_memory` writes `state/memory.json` and then `state/versions/`. If `E_commit` fails afterwards, row 103 skips the later steps but the written memory stays, and the next run's `read_memory` trusts it.

No counterexample found for:
- **Cycles.** I traced Kahn's order by hand and it matches the evidence output.
- **Protected-path traversal in plan.json.** `normalize()` collapses `../budget.json`, so plan-check still catches it.
- **The claude-call ceiling.** The shortlist cap and "never re-send" hold: `E_scores` checks `shortlist.length` against the cap.
