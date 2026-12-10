## Problems

**1. High: §1 S4 and §2 edge S4→S7 (liveness runs before anyone has selected anything)**
- **Counterexample:** S7 makes claims "about each posting a worker selected." S4 depends only on S3, so it picks "chosen postings" before S5 and S6 have scored anything. Worker B selects posting #61, but S4 stopped at its 40-posting cap and checked #1–#40. S7 then has to claim "live" for #61 with no liveness record.
- **Why it fails:** "Chosen" is never defined, and the selection it needs comes from steps that run later. The S4→S7 condition checks only that existing records are well-formed, not that every selected posting has one.
- **Fix:** Add edges S5→S4 and S6→S4 so S4 checks exactly the selected set. Add to S4→S7: "every posting named in a claim has a liveness record, or the claim is withdrawn as `unchecked`."

**2. High: §2 precondition 3 and §3 edge S1→S3 (the memory preconditions contradict the order and the one-time rule)**
- **Counterexample, first run:** S0 runs first and requires `memory.json` to exist with "S1 completed", but S1 is the step that creates it. S0 fails and the run refuses by its own rules, or S0 gets skipped to make progress.
- **Counterexample, second run:** S1 is "one time only," but S1→S3 requires `version == 1`, 975 postings, and every `first_seen.run == 2026-11-26…`. After S9 writes v2, S3 refuses forever.
- **Why it fails:** The graph has no S0→S1 or S0→S3 edge, so "acyclic" hides that S0's check can't be true at its position. The S1→S3 test is written for one run only.
- **Fix:** Split S0 into S0a (auth and budgets, before S2) and S0b (memory check, after S1). Make S1 conditional ("skip if `memory.json` exists"). State S1→S3 as "the version equals the one recorded, and the first-seen runs are a subset of known runs."

**3. High: §4 (logged-out row), §3 edge S5,S6→S7, and S9 (the degraded path breaks its own conditions and loses postings)**
- **Counterexample:** Claude is logged out, as it was at 20:24 today. S0 skips S6 and S7's sponsorship extraction, but S9 still writes memory v2 with all ~79 postings now "remembered." Next run they are "still listed," not "new," so Worker B never scores them.
- **Second failure:** S5,S6→S7 requires notes from both workers and S7 requires sponsorship claims. Skipping S6 either fails that edge, so S7 "refuses," or leaves sponsorship claims unspecified.
- **Third failure:** S0 trusts `claude auth status`, yet at 20:24 the plan itself says status and a real call can disagree. If a call fails mid-run, there is no path for it.
- **Fix:**
  - Add per-posting `scored_by` coverage to memory, and have S9 mark postings as `pending_B` when B didn't score them. S3 treats `pending_B` as new next time.
  - Define the S5,S6→S7 edge for "worker skipped" (sponsorship becomes `not assessed`).
  - Make S0 do one real minimal Claude call, and treat any later auth failure as the "worker skipped" case.

**4. High: §4 (stale write row) and S9 (the retry reuses evidence that no longer matches)**
- **Counterexample:** Another writer commits v2 while this run is mid-flight. S9 re-reads, recomputes the diff against v2, and writes v3. Some "new" postings are now already known, but the notes, claims and S8 checks were all made against the old diff.
- **Why it fails:** The report then asserts claims that were checked against a different base. "Recompute and try once more" also conflicts with the rule that a failed check is never retried identically.
- **Fix:** After a stale write, rerun S3 and re-validate S7 and S8 on the changed postings (or drop to "report only, no memory write"). Also add the notes-file stale path, which §7 mentions but §4 never gives a limit or stop for.

**5. High: §3 edge S2→S3, S4's verdict list, and §6 "In neither: gone" (unknown states get forced into "gone")**
- **Counterexample, partial list:** A board paginates and the request budget runs out after page 2 of 5. The edge accepts `exit == budget-exhausted`, and "board status ok" is never defined. S3 reports the postings on pages 3–5 as "not listed" and S4 may confirm "gone."
- **Counterexample, failed lookup:** A liveness lookup times out or returns 429. S4 allows only `live`, `gone` or `conflicting`, and "no verdict without a saved response" means there is no verdict at all.
- **Why it fails:** §6 says "in neither: gone," but §4 says a failed board is "cannot tell," so the two disagree. Missing data is read as removal.
- **Fix:** Define board `ok` as "every page fetched and the count equals the board's reported total." Add `unknown` to S4's verdicts. Reword §6 to "gone only when both the complete list and the lookup say so."

**6. High: §7 premortem (the demonstration runs against real state, and the plan contradicts itself)**
- **Counterexample:** The naive no-version-check writer and the planted "mark every posting relevant" posting run through the same `notes/notes.json` that S9 and the report use. The lost-update demo clobbers real notes, or the synthetic posting is entered into memory and the report as a real one.
- **Why it fails:** S5 and S6 are permitted to write notes only through the versioned write, yet the demo requires an unversioned writer. No sandbox or label-exclusion rule is stated.
- **Fix:** Run the demos on a copy (`demo/` directory with its own notes and memory). Mark the planted posting `synthetic`, and add an S8 check that no `synthetic` id appears in memory v*N+1* or REPORT.md.

**7. Medium: §3 edges S5,S6→S7 and S7→S8 (the evidence conditions can't be tested as written)**
- **Counterexample:** Worker B silently skips 30 of 79 postings. "Number of notes equals the number of postings that worker scored" holds trivially, so the check passes.
- **Counterexample:** The sponsorship claim's quote is invented. S7→S8 only requires that a quote field exists. S8 "runs every claim's check," but the checks per claim type are never defined.
- **Also missing:** What a caught planted error does to the real report, and what happens if the planted error is not caught. There is also no test for "posting flagged as containing instructions."
- **Fix:**
  - State that notes per worker equal the S3 new-set size, or each skipped posting has a recorded reason.
  - Define the checks: the quote must be a substring of the saved posting text, and location and pay must equal the source field.
  - Say that an uncaught planted error stops the run, and that the planted claim is stripped from REPORT.md.
  - Give the injection flag a deterministic test.

**8. Medium: §5 budgets (the numbers don't hold up, and nothing is enforced)**
- **Counterexample:** The "79 new postings" is hard-coded, but the new count is unknown until S3. With 79 postings at 2 calls each that is 158 calls, leaving 42 for extractions; if workers select more than 42 postings, the 200-call cap is exceeded mid-S7.
- **Counterexample, time:** The 300-second budget covers "network steps" only, so 150+ sequential Claude calls have no wall-clock cap.
- **Also unstated:** The 40-posting cap on S4 isn't in the budget table, and nothing says which step wins when S2 and S4 compete for the 80 requests. Nothing prevents the agent from editing PLAN.md, even though "only Siddi" may change a budget.
- **Fix:** Derive the Claude budget from the actual S3 count at run time and record it in `preflight.json`. Add a Claude wall-clock cap and a per-step request cap (S2 ≤ 40, S4 ≤ 40). Give S0 a hash check on PLAN.md's budget section against the last committed §8 entry.

## Verdict

No, the order is not executable as written: S0's "memory exists" check sits before S1, which creates it, and S4 runs before the S5/S6 selection it depends on. The thing most likely to stop it is S0's Claude login check, which failed at 20:24 today and sends the run down a degraded path whose edge conditions (S5,S6→S7) contradict it.
