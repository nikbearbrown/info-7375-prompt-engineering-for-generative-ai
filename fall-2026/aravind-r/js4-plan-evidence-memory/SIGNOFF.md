# Sign-off — Job-Search Agent 4

## Checked
- Plan executability: test/plan-check.test.mjs (acyclic-but-not-runnable; request paths run through the policy's checkRequest after review #1; 73d98d94 red, be2a5795 green) and test/policy-routes.test.mjs (single-posting routes, strict ids, every route per host tried; 8ce55065 red, 6310bdc1 green). Final plan-check: runnable: YES (7b7c4538).
- No run without a runnable plan: test/preflight.test.mjs (2e04b759 red, f867d960 green), exit 12 otherwise.
- Budgets from budget.json, no identical retry: test/policy-budget.test.mjs (606e2b29 red, 045f62e4 green); claude -p timeout against wall time: test/claude-timeout.test.mjs (743acac5 red, 2c37b924 green).
- Gone only on a single-posting 404, never from absence in a listing: test/edges.test.mjs (f9b12081 red, 1b73f47b green). Live, day 2: 8 remembered-live postings returned 404 and memory moved them to gone with check provenance.
- A failed listing never marks postings removed: E_diff per board, test/edges.test.mjs (9dc6fbf0 red, 8ba68591 green).
- Planted summary error caught (trace 42, summary 99): test/verify-summary.test.mjs (e647c0e0 red, da1b42ec green) and run ba738071. Withheld summary exits 13: test/report.test.mjs (f7030d4e red, 69d1c6a6 green).
- Degraded claude calls exit 10, not 0: test/run.test.mjs (ae82a806 red, b9cb34df green).
- Memory CAS, atomic write, provenance, seed guard: test/memory.test.mjs (8b122c3b red, f562cc9c green). Stale write rejected: on a private memory file in the demo (b3c6f0f7), and on the shared state/memory.json in premortem trigger #1 (640a3fe8): watcher B exit 12, no version written. Merge after a stale write: test/run.test.mjs (78bbc614 red, c70f79ad green) and trigger #2 (f458a054).
- Injection stays data: test/injection.test.mjs (a7b4dc2d).
- Quote-grounding on one live model quote: day 3b (4c4ba0d1).
- Suite: 206/206 (run at 25d5cd65, output committed in b53f3c29).

## How
- By hand (2026-12-06): I verified review counterexamples #1–#3 against policy.mjs, plan-check.mjs (host check at line 112, per the erratum), edges.mjs and PLAN.md. I opened boards-api.greenhouse.io/v1/boards/stripe/jobs/8172510 in a browser at about 17:33 ET and got {"status":404,"error":"Job not found"}. My first screenshot was deleted; the saved screenshot of the same page was taken at 17:38 ET (evidence/manual/20261206-1738ET-gh-stripe-8172510-404.png). I grepped the day-3b quoted sentence: it is in that run's raw/gh-stripe.json, i.e. in the source, not only in the model's output. I listed state/versions: v1–v7 with no gaps, matching the run history. The one stale-write rejection on state/memory.json (trigger #1, watcher B) produced no version; trigger #2's stale write was followed by a merge that produced v5. I read trigger #1's INTERLEAVE.md: B started first, A exited 0 at 22:04:35.449Z, B exited 12 with STALE_WRITE 60 ms later.
- By a test I wrote before reading Claude's code: none. Claude Code wrote every test, before its own implementation, with red outputs saved. I did not write them.
- By recomputation: summary-vs-trace and E_diff recompute from saved raw responses. That is Claude-written code recomputing, not me.
- With Claude's help: all code, tests, runs and evidence files; the plan review (a fresh Claude subagent)

## Not checked
1. The pay check has never seen a live model claim. Day 3b's selection rule picked $ figures that were not pay; the 27 Spotify postings with real pay figures (25 ranges, 2 hourly rates) were never reached.
2. Claim wording vs. quote: "No sponsorship; …" passed because the quote is verbatim, but the claim says more than the quote. Nothing checks that.
3. Same-posting merge (fc9a5ff7): a writer with an older listing reverts gone → live silently. Design defect, unfixed.
4. Obedient model (da6db402): a model quoting the injected sentence as sponsorship is marked supported.
5. Remote status from text: the check reads structured fields only and missed "in-office environment".
6. Location claims only show the model copied the field it was shown.
7. Day 2: 225 removed postings beyond the 4-per-board cap are unconfirmed, not checked.
8. Review #9 (no runtime guard on protected files) and #10 (a failed E_commit leaves written memory).

## Not claiming
- That any posting's sponsorship status is known. The agent reports what employer text says, when it says anything.
- That the two watchers are independent opinions: same code, same model, different boards.
- That removal detection is complete.
- That model extraction is accurate in general: 14 model claims across two runs.
- Anything about boards other than Stripe (Greenhouse) and Spotify (Lever).

Signed: Aravind Ravi, 2026-12-06

## Driver's seat
| Claude should | I should | Why |
|---|---|---|
| Write code and tests test-first; save red and green output | Decide what "done" means for each step and check the evidence exists | Claude can satisfy a test it wrote; whether it's the right test is my call |
| Run the review as a fresh-context subagent | Verify each criticism in the code and choose the counterexample | The reviewer is the same model; agreement isn't confirmation |
| Draft predictions and the premortem | Approve them before anything is triggered, and hold the commit order | A prediction only counts if it's committed before the result |
| Report what a check can't see (e.g. location copy) | Decide which checks count as independent of the generator | See below |

Why deciding independence stays mine: Claude Code wrote both the generator and the checks, in the same session. It flagged the location check as copying the same field, but whether a check is independent enough to rely on is a judgment about what I'm willing to sign. If the system that produced a claim also certifies its own verifier, it has graded itself.
