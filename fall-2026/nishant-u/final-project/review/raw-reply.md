# Review of PLAN.md (JS4 v1) against the Chapter 10 checklist

Reviewed by Claude (Opus 5.5) on 2026-11-29. The most serious problems come first.

---

## A. Order: the plan is acyclic but cannot run as written

**1. P7 needs P1's version, but no edge brings it there.**
- **What's wrong:** The P7→P8 evidence says expected_version must equal "the version read in P1". But P7's only input is "verified facts", and the dependency list has no P1→P7 edge. So P7's inputs are not all present when it starts, even though the plan says they are.
- **Counterexample:** An implementation that follows the plan's inputs exactly has P7 read memory.json again to get expected_version. If W-GH commits between P1 and P7, the proposal carries the new version. The P8 stale-write check passes, and changes based on an old snapshot are merged over newer data.
- **Fix:** Add a P1→P7 edge. Write P7's input as "verified facts + snapshot.version from P1". On that edge, test that the proposal's expected_version equals the version in P1's saved snapshot file, not the live file.

**2. P6 checks a summary that doesn't exist until P9.**
- **What's wrong:** P6 "recomputes every number in the run summary from the trace". The summary is written in P9, after P6, P7 and P8. The refusal "summary number differs from trace, so not published" therefore has nothing to compare when it would need to run.
- **Counterexample:** P9 writes "new postings: 7" by counting all new IDs, including the ones the filter rejected. The trace holds 4 accepted. Nothing checks the report after P9, so it ships with the wrong number.
- **Fix:** Either (a) have P6 output the authoritative numbers and P9 only display them, with an edge test that every number in report.json equals P6's output, or (b) add a P10 step, "verify report against trace", that runs before publishing. Also say what "not published" means. P8 has already changed memory by then, so state whether that commit stands.

**3. P9 consumes "everything", but its only incoming edge is P8→P9.**
- **What's wrong:** The report needs P2's per-board status, P4's per-job statuses and P6's verdicts. None of these has an edge into P9 or evidence attached.
- **Counterexample:** P4 runs out of budget after 3 of 6 checks. P9 sees only the P8 result and reports nothing about the 3 unconfirmed postings.
- **Fix:** Add edges P2→P9, P4→P9 and P6→P9, each with evidence. Example: "report.json lists every board with its HTTP status and every P4 job with its status or `unchecked`."

**4. P8 can't enforce "marking gone needs P4 evidence" because it never receives P4's output.**
- **What's wrong:** P8's inputs are the proposal and memory.json. The rule depends on P4 records that P8 can't see.
- **Counterexample:** A bug in P7 writes `status: gone` for an Ashby posting, or for a Greenhouse posting whose check returned 503. P8 merges it, because nothing it can see contradicts the change.
- **Fix:** Make P8's input include P4's saved status records. P8 rejects any gone-change that lacks a matching record with the same run_id, job_id and status 404.

---

## B. Budgets: the "executable" claim is false

**5. Retries are not counted in the budget arithmetic.**
- **What's wrong:** "3 + 6 = 9 ≤ 10" ignores the 5xx/timeout retry the plan itself allows. The worst case is 18 requests. The 60-second budget is never checked against anything.
- **Counterexample:** Greenhouse returns a 502 on both board lists, and both retries succeed. That is 5 requests before P4 starts, leaving 5 for 6 checks. Every run like this is "deferred" even though the plan calls the order executable.
- **Fix:** Either reserve retries ("3 lists + 6 checks + at most 1 retry = 10, and a second retry is refused") or state the real worst case. Define which step yields when the budget is tight. Add a time check, for example "P4 does not start a request with less than N seconds left".

**6. Defer doesn't say what happens next.**
- **What's wrong:** "Defer: the budget runs out" names no step boundary. It doesn't say whether P5–P8 still run, whether memory is committed, or what exit status P9 writes.
- **Counterexample:** The 60 seconds run out in the middle of P5 with 2 of 5 accepted postings processed. One implementation commits those 2 as complete, and the other 3 are never looked at again because they are now in memory and no longer "new". Another implementation commits nothing. The plan allows both.
- **Fix:** For each step, write the defer behaviour. Example: "time runs out before P8, so skip P7–P8, memory is unchanged, P9 writes `exit: deferred` listing unprocessed IDs." Or: "P4 runs out of budget, so P7 proceeds and unchecked IDs are written as `unconfirmed` with last_checked_at unchanged."

**7. Memory has no "unconfirmed" state, and oldest-first checking starves the same postings forever.**
- **What's wrong:** Defer writes "unconfirmed", but the P1 schema has only source and observed_at, with no status field. It's also unclear whether observed_at means first seen or last seen. Ordering P4 by oldest observed_at means the same postings head the queue every run.
- **Counterexample:** Six old postings are off the list, but their per-job URL still returns 200 (hidden but reachable). They are the oldest, so they use all 6 checks in every run. The seventh candidate is never checked.
- **Fix:** Add `status ∈ {live, gone, absent_from_list, unconfirmed, unverified}`, `first_seen`, `last_listed` and `last_checked_at` to the schema and to the P1→P3 evidence. Order P4 by oldest `last_checked_at` first. Say what a 200 on the per-job check produces (for example `live_unlisted`).

**8. The budget source and "who changes it" can't be checked by anyone.**
- **What's wrong:** The plan says budgets are "changed only by me, with a dated amendment". It doesn't say where the running agent reads them from, or how a reader of a run would know which budget applied. There is also no budget for model tokens or cost in P5/P6, which presumably call a model to apply FILTER.md.
- **Counterexample:** A config file sets requests=20. The run uses 14 requests, and nothing in report.json shows the budget differed from PLAN.md.
- **Fix:** Load budgets from a file outside the output root. Record its hash and values in report.json. Refuse to start if the values don't match the latest dated amendment in PLAN.md. Add a token or cost cap for P5/P6.

---

## C. Evidence that a stranger can't test, or that tests the wrong thing

**9. The P2→P3 evidence contradicts itself on empty boards.**
- **What's wrong:** "A 200 with valid JSON and a jobs list counts as parsed" means a 200 with `{"jobs": []}` counts as parsed. "A failed or empty board contributes no IDs" is ambiguous: an empty list can be read as "no IDs listed", which makes every remembered posting a gone candidate. P3→P4 only requires that the board "parsed successfully", which the empty board did.
- **Counterexample:** Instacart's board returns 200 with an empty list during a migration. All 40 memory-live instacart postings land in gone_from_list. P4 checks 6, and if the per-job endpoint is also down (404), they are marked gone. That is exactly the JS2 failure.
- **Fix:** Define three outcomes: `parsed_nonempty`, `parsed_empty` and `failed`. Only `parsed_nonempty` produces gone candidates. Add a sanity limit: if listed count is less than 50% of memory-live for that board, produce no gone candidates and flag the board.

**10. Treating a 404 as proof of "gone" is unconditional, and other status codes are undefined.**
- **What's wrong:** The plan defines only 404 → gone and 5xx/timeout → retry. A 200, 301/302, 403 or 429 on a per-job check has no defined outcome. A 404 is accepted even when it comes from a wrong board token or a URL-building bug.
- **Counterexample:** A typo in the board slug (`instacrat`) sends every per-job GET to a 404, so 6 live postings are marked gone. Or a 429 arrives: it isn't retried, isn't gone, and isn't recorded as anything.
- **Fix:** Accept a 404 as gone only when the same board's list request returned `parsed_nonempty` in this run, using the same base URL. Map every other status to a named outcome (200 → live_unlisted, 429/403 → unconfirmed, redirect → unconfirmed with no redirect followed).

**11. An exact-substring quote doesn't prove the claim.**
- **What's wrong:** The P5→P6 test checks that the quote is in the raw field. It doesn't check that the quote supports the value claimed. P6's verified/contradicted/unverified rule is never written down, so a stranger can't reproduce a verdict.
- **Counterexample:** The raw text is "We are unable to offer visa sponsorship." The claim is `sponsorship: yes` with quote "offer visa sponsorship". The substring test passes, and P6 has no written rule that catches it.
- **Fix:** For each claim type, write a decision rule. Examples: sponsorship is `yes` only if the quote matches an affirmative pattern list and has no negation within N words; pay must parse the quote into numbers equal to the claimed range. Store the matched rule id with each verdict.

**12. Some claims have no raw field to quote.**
- **What's wrong:** "New" is a fact about memory, and "live" is a fact about the list response. Neither is a quote from the posting's text. "Not mentioned" is a real sponsorship or pay outcome that can't be quoted. Under the "claim without a quote" refusal, all of these are refused. Under P6 they would be "unverified". The plan says both, which conflict.
- **Counterexample:** A posting says nothing about sponsorship. P5 can't produce a quote. Depending on which rule wins, the posting either has no sponsorship claim or the run treats it as a refusal. Also, P6 can't verify "new" at all, because memory isn't among P6's inputs.
- **Fix:** Allow evidence of types `quote`, `trace_ref` (for new/live: the P1 snapshot and P2 listed IDs) and `absent` (a field searched with no match, recording the search terms). Give memory/snapshot to P6 as an input. State once whether a claim without evidence is refused (dropped and logged) or labeled unverified.

**13. The quote's text form isn't defined.**
- **What's wrong:** Greenhouse's `content` field is HTML-escaped, so "exact substring" depends on whether it is checked before or after unescaping and stripping tags.
- **Counterexample:** A quote of "R&D" fails against a raw field containing `R&amp;D`, so a correct claim becomes unverified. The reverse also happens: a quote taken from text rendered by the model fails on the raw string.
- **Fix:** Name a single normalisation function (unescape → strip tags → collapse whitespace). Save its output as a run file and test the substring against that saved file.

**14. P3, P5 and P6 have "Permission: none", so their outputs are never saved and their edges can't be audited.**
- **What's wrong:** A stranger can't check "gone_from_list contains only IDs from parsed boards" or "every quote is a substring" after the run, because those results exist only in memory.
- **Counterexample:** A reviewer disputes a verdict a week later. The claims and verdicts are gone, and only the report remains.
- **Fix:** Give P3, P5 and P6 write_run_file. Save diff.json, claims.json and verify.json, each recording the sha256 of its inputs.

---

## D. Missing paths

**15. Postings the filter rejects, or that lack fields, are never saved, so they come back as "new" every run.**
- **What's wrong:** P5 creates claims only for accepted postings. P6→P7 lets only verified claims and unverified-labeled facts into memory. A posting the filter rejected, or one without a location (which fails P3→P5), never enters memory.
- **Counterexample:** A Faire posting with an empty location is dropped at P3→P5 in every run, filtered again in every run, and reported as new forever. Or a rejected posting reappears in every report's "new" count.
- **Fix:** Every listed ID goes into memory as `seen`, with its filter verdict and verdict version. "New" means not in memory under any status. Postings that fail the edge check are stored with the reason and reported once.

**16. A posting that comes back can never be live again.**
- **What's wrong:** new = listed − memory. A posting already marked gone is in memory, so when it reappears it isn't new and nothing changes it back to live.
- **Counterexample:** Instacart closes a job, it 404s, and it's marked gone. Two weeks later they reopen it with the same ID. It is listed, but memory keeps it gone indefinitely and it never appears in a report.
- **Fix:** In P3, add `reappeared = listed ∩ memory[status ∈ {gone, absent_from_list}]`. Send these through P5/P6 and record the change from gone to live.

**17. Ashby absences have no route to memory.**
- **What's wrong:** P4 covers only Greenhouse, and the only route for absence facts into P7 is P4→P7. The plan says Ashby postings become "absent from the published list", but there is no edge that carries them.
- **Counterexample:** Poshmark removes 5 postings. P3 computes them, P4 skips them, and P7 never receives them. They stay live in memory and are reported as current.
- **Fix:** Add a P3→P7 edge carrying Ashby gone_from_list, with evidence: "status set only to `absent_from_list`, never `gone`, and only if the Ashby board was `parsed_nonempty`."

**18. The completion condition is met by a run that fetched nothing.**
- **What's wrong:** "All steps ran, and every reported claim is verified or labeled" holds when there are zero claims.
- **Counterexample:** All three boards return 503 twice. There are no IDs and no claims. Every step "runs", the exit is `complete`, and the report says "no new postings".
- **Fix:** Completion should require every board to be `parsed_nonempty` and P4 to have finished within budget. Otherwise set exit to `degraded`, `deferred` or `halted`, listing the status of each board and step.

**19. "Halt" doesn't say whether a report is written, and some failures aren't covered.**
- **What's wrong:** The plan doesn't say if P9 still runs after a halt, so a halt may leave no exit status. P2 is listed after P1, so it's unclear whether a P1 failure stops P2 from spending budget. Several failures are covered by no rule: memory.json parses but one posting lacks observed_at (the P1→P3 edge fails), an unknown `source`, or a malformed per-job body.
- **Counterexample:** One posting in memory is missing observed_at. It's not "unreadable", so no halt fires, the edge evidence fails, and the plan doesn't say what happens. A naive run skips that posting, and it's treated as new.
- **Fix:** State that any failed edge check on the path to P8 halts the run. On halt, P9 always writes report.json with `exit: halted`, the failed edge, and the step reached. P2 doesn't start unless P1→P3 passed.

**20. Retry rules leave 429 and backoff undefined.**
- **What's wrong:** Only 5xx and timeouts are retried. The plan gives no backoff, and a 429 has no defined outcome.
- **Counterexample:** A 429 on the Ashby list is treated as `failed`. The board contributes nothing and the run may still count as complete (see #18).
- **Fix:** Classify 429 as `failed`, with no retry inside the 60 seconds, and as degraded. Set a fixed backoff for 5xx and include it in the time budget.

---

## E. Two workers

**21. Under the shared version rule, two workers mean one of them halts on every run.**
- **What's wrong:** Both workers read version N in P1. The first commits N+1, and the second's P8 is stale. The plan forbids automatic retry, so the second always halts. Separately, notes/notes.jsonl isn't the output of any step and isn't covered by any permission. The plan says both workers use "the same version rule", but that rule is only defined for memory.json at P8.
- **Counterexample:** W-GH commits v8. W-ASHBY's proposal expects v7 and is rejected. Ashby findings never land unless you merge them by hand, every run.
- **Fix:** Pick one of these: run the workers one after another (W-ASHBY's P1 starts after W-GH's P8); split memory by source, with a version per board file; or define a merge step that keeps the proposal if the changed keys don't overlap, with a test written down. Add notes.jsonl as an explicit step output with an append-only permission and its own version check.

**22. The budget isn't split between workers.**
- **What's wrong:** It doesn't say whether "10 requests, 60 seconds" is per worker or shared, or how a shared counter works across two processes.
- **Counterexample:** Each worker assumes it has 10 requests. Together they use 16, while the report claims ≤10.
- **Fix:** Give each worker an explicit allocation (for example W-GH: 2 lists + 6 checks + 1 retry; W-ASHBY: 1 list + 0 checks), recorded separately in report.json.

---

## F. Permissions

**23. The allow-list, output root and redirect policy are never listed.**
- **What's wrong:** The refusals "host off the allow-list" and "write outside the output root" can't be tested, because neither the hosts nor the root is named. The plan also doesn't say whether redirects are followed.
- **Counterexample:** The allow-listed host returns a 302 to a CDN or tracking domain. If the HTTP client follows it automatically, a request reaches a host that isn't allowed, and no refusal fires.
- **Fix:** List the exact hosts and path prefixes, for example `boards-api.greenhouse.io/v1/boards/{faire,instacart}/…` and the specific Ashby posting-API path. Turn off automatic redirects and treat a 3xx as `unconfirmed`. Write out the output root as an absolute path pattern including `runs/<run_id>/`.