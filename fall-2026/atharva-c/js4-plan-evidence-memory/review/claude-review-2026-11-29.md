# Claude review of PLAN.md v1.0 (verbatim)

- **Reviewer:** a fresh Claude subagent (general-purpose, Opus 5.5) started from the Claude Code desktop session that drafted the plan. It was given only file paths and the assignment's plan requirements, not the drafter's reasoning, and told to find concrete counterexamples, read-only.
- **Reviewed:** `PLAN.md` and `plan.json` at commit `3586d97`, plus `agent/loop.py`, `agent/policy.py`.
- **Received:** 2026-11-30 ~04:33 UTC (Nov 29, 11:33 pm ET).
- **The prompt sent:**

> You are reviewing a run plan for a student's job-search agent (course assignment). Be a hard, specific reviewer. Do NOT edit any files — read only. Read: PLAN.md, plan.json, agent/loop.py and agent/policy.py (existing collector code the plan reuses). The assignment requires the plan to have: steps with inputs/outputs/permissions; a dependency graph with no cycles plus an answer to "is this order actually executable?" (acyclic is not runnable); evidence on every edge as a condition a stranger could test; stop conditions and refusal paths (a failed check is not an identical retry); budgets and who can change them. Your job: find concrete counterexamples — specific situations (inputs, states, timings) where following this plan as written produces a wrong result, an unrunnable step, a false memory, or a check that cannot actually catch what it claims. Prioritize problems that would make the agent remember or report something false. Also check: whether plan.json's needs/makes actually match PLAN.md's table and edges; whether any edge condition is untestable or tautological; whether any step's order is wrong. Report: a numbered list, most serious first. [...] Keep it under 900 words. No praise.

(Full paths were in the original prompt; shortened here.)

---

Files read: PLAN.md, plan.json, agent/loop.py, agent/policy.py, plus budget.json, boards.json and seed/. I edited nothing. Most serious first.

1. **A failed board makes the agent remember its postings as gone.** Day 2: Affirm returns 503 twice, or 200 with zero jobs ("flagged"), or is "skipped" when the budget runs out. S3 produces no Affirm uids, so S4 puts all ~218 remembered Affirm postings in `not_listed`. The S4→S9 checks still pass, since `not_listed ⊆ remembered` holds, and S9 records them as no longer listed. (The S2→S3 check would actually stop on flagged/skipped boards, because it only allows `ok|failed`. That contradicts §5, which says to continue.) **Fix:** S4 computes `not_listed` only over boards whose status is `ok`. Remembered postings on other boards stay `unchanged/unobserved`. Add that to the S4→S9 check. Make the S2→S3 status set match §5.

2. **Memory keeps facts that S8 just failed.** §5 says memory is still written when claims fail. But S9 takes S6 notes (location/remote/sponsorship scores) directly, and those are the same facts S7 claimed. If S8 fails "remote=true" for posting X, the wrong note still goes into memory with a valid `source`. **Fix:** S9 drops, or marks `unverified`, every fact behind a failed claim, and the S8→S9 check covers this.

3. **Two different "new" counts in one run folder.** S2 reuses `Loop` with `seen=`, so report.json gets its own `new` from `out/seen.json`, and live runs rewrite that file (loop.py lines 232–237, 327–328). Day 1 is a replay and never writes `out/seen.json`, so on Day 2 report.json says all ~400 jobs are new while diff.json says something else. S8 re-derives from raw/trace/report only (plan.json S8 has no `memory` or `diff`), so it cannot check a "new" claim against memory. It can only agree with report.json. **Fix:** S2 runs with `seen=None` and never writes `out/seen.json`. Give S8 `memory` and the S1 base as inputs.

4. **Seeded facts get the wrong date (unsure how S9 sets it).** §7 says every fact has `observed_at`, but doesn't say from what. If it is the run's clock, Day 1 stores Nov 23 listings as seen Nov 29. Day 2's "new" then means new since Nov 23 but reads as new since yesterday. **Fix:** `observed_at` = when the source was captured (the seed's run_id time), plus `seeded: true`. Day 2 reports the gap between the two observations.

5. **The liveness step (S5) can stop the whole run.** `extract_jobs` stores `absolute_url` and `hostedUrl`, which point at boards.greenhouse.io, company career sites or jobs.lever.co. None of these are on the allow-list. If S5 GETs the stored URL, that's a policy violation, and §5 says that stops the run with nothing written. The plan also never says what a 404 means, or what to record when a posting is missing from the list but its page returns 200. **Fix:** build API URLs from uid (`/v1/boards/{b}/jobs/{id}`, `/v0/postings/{co}/{id}`). Define 404 → `gone`, timeout/5xx → `unknown`, and define the listed/live conflict case.

6. **Steps that cannot run as written.**
   - `Policy.check_write` only allows `out/` and protected files, so S6 (`notes/`) and S9 (`state/`) are blocked. Changing the policy is not a step in the plan.
   - Some steps write files their permission doesn't allow:
     - S3 writes postings.jsonl with only `read`.
     - S4 writes diff.json with `none (pure)`.
     - S8 writes verify.json and marks the summary with only `read`.
   - Day 1 skips S5, but plan.json S7, S8 and S9 all need `liveness`. Check (a) fails, or plan_check doesn't model the skip.
   - **Fix:** add write-out to S3, S4 and S8. Make extending the policy a step before S6. Have S5 on Day 1 write an empty `liveness.jsonl` with `skipped: seeded`.

7. **The time budget is shared, so S2 can still starve S5.** §3 risk #2 says separate request budgets stop S2's retries from starving S5, but the 60 s limit is shared. Three boards that time out (10 s + 2 s wait + 10 s each) use 66 s. 20 liveness calls × (0.5 s pause + up to 10 s timeout) is also far over 60 s. Separately, `max_liveness_requests` is not in budget.json, so reading it crashes with KeyError. **Fix:** give S5 its own seconds budget and add the keys before the run.

8. **Stale-write handling contradicts itself.** The §5 table says reject and exit `stale-write`. The paragraph below says re-read, recompute S4 and write again. The retry recomputes only S4, so S5's sample and S8's verdict belong to the old base. "Still consistent" is not defined, and there is no retry limit. **Fix:** on a stale write, exit. A new run starts over from S1.

9. **Several edge checks are tautological** (the same code produces both sides):
   - S2→S3: raw files = request events. Both are appended in the same loop step.
   - S3→S4: parsed count = report `jobs`. Both come from `extract_jobs`.
   - S4→S5: `new ∩ remembered = ∅` and `not_listed ⊆ remembered` follow from the definitions. A diff that drops `not_listed` entirely still passes. Use instead: `remembered = still_listed ∪ not_listed (scoped as in #1)`, `not_listed ∩ today = ∅`.
   - S7→S8: only checks that the evidence file exists. Require that a pointer (file + JSON path) resolves to the claimed value.
   - S6→S7: if worker B's write is rejected and not retried, the count still balances. Require one accepted write per worker.

10. **Which raw file S3 parses after a retry is not defined.** Robinhood a1 = 503 HTML, a2 = 200. If S3 parses every raw file, the a1 body fails "wrong shape". **Fix:** S3 uses the last attempt per board whose status is 2xx.

11. **A crash during S9 can block every later run.** The S1→S4 check is version = number of history files. S9 writes `seen.json` and `history/v000N.json` as two separate, non-atomic writes. A crash between them breaks that check on every later run, and there is no recovery path. A leftover lock file has the same effect. **Fix:** write the history file first, then rename `seen.json` into place. Define how to recover a stale lock.

12. **plan.json and PLAN.md disagree.** Edges derived from plan.json's needs/makes include S2→S7 (report, trace), S2→S8 (raw), S5→S8 and S6→S9. None are in PLAN's edge list, so they have no evidence condition. PLAN has S0→S1, but plan.json S1 needs nothing. S7's needs lack `raw`/`postings`, yet location/pay/sponsorship claims need posting text. S5's permissions differ (write-out appears only in plan.json). These PLAN edges also have no condition: S0→S1, S0→S6, S3→S6, S1→S5, S4→S7. **Fix:** generate the edge list from plan.json and give every edge a condition.

13. **Who owns the budget is unclear.** budget.json's note says it changes via GATE.md. PLAN says via PLAN.md. "The agent can write it with `--approve`" doesn't say who passes `--approve`. The Claude-call budget lives only in prose, so no code enforces it. **Fix:** pick one controlling document. State that only the user passes `--approve`. Add `max_claude_calls` to budget.json.
