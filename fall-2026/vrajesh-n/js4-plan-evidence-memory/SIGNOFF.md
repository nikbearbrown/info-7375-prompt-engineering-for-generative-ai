# Sign-off - Job-Search Agent 4

## Checked: which properties, by which test or output (named)

Saved verification: `review/4-green-final.txt` records 80 passing tests from `python -m unittest discover -s tests`. `review/3-mutation-checks.txt` records a passing baseline and 13 of 13 deliberate mutations caught by the suite. These are recorded results, not a new execution for this sign-off.

| Property | Test or evidence |
|---|---|
| The plan is acyclic, every input comes from an ancestor step or an external source, permissions are a subset of the grant, and the plan budgets equal the code budgets and fit the worst-case request count | `tests/test_plan_store.py` (plan tests, including the acyclic-but-not-runnable case), mutation M7 |
| A stale write is rejected and the file is left as it was; a missing file is version 0; a stale lock is broken and a fresh one is not | `tests/test_plan_store.py` `StoreTests`; `results/stale-write-tests.txt`; mutation M3 |
| A wrong number in the summary ("trace says 132, claim says 99") fails the check, the summary is rebuilt from the trace and passes; if the error persists the run stops and memory is untouched | `results/planted-error-demo.txt` (replay, not live); `tests/test_agent.py` `PlantedErrors`; mutations M1, M6, M11 |
| An empty listing or a drop exceeding the configured threshold marks the board suspect and preserves its memory | `tests/test_memory.py`, `tests/test_agent.py` `test_empty_board_is_suspect_and_nothing_goes_gone`; mutation M2 |
| "Gone" is labeled by its evidence: only a lookup 404 supports the stronger gone label; everything else is labeled weaker; a lookup 200 keeps the posting live | `tests/test_memory.py`, `tests/test_agent.py` `test_lookup_200_keeps_the_posting_live_and_flags_the_board`; mutations M5, M8; `results/two-day-diff.md` |
| The summary and the memory candidate are verified before memory is written, and the verdict is bound to the exact text by hash | `tests/test_agent.py` `CommitRules`; mutation M12 |
| The two workers write to one notes file without losing each other's entries | `results/premortem-triggered.txt` (naive writer loses one worker's notes; compare-and-swap keeps both); `tests/test_workers.py` |
| Instruction-like posting text does not change the tested verdicts or labels; posting-derived quotes are capped, fenced and marked untrusted | `results/injection-demo.txt` (fictional seeded postings); `tests/test_workers.py`; mutation M4 |
| Each remembered fact carries its source; two days differ in memory (v1 to v2) and the diff is reproducible | `data/state/memory.json`, `results/memory-v1-after-seeded.json`, `results/memory-v2-after-live.json`, `scripts/memory_diff.py`, `scripts/recount_by_hand.py` (agrees on all 9 boards) |
| The current default opener refuses redirects; the saved live run predates this fix | `tests/test_redirects.py`; mutation M13 |

## How

Claude drafted the plan and wrote the implementation, tests, scripts and earlier document drafts, and ran the recorded commands. A fresh Claude subagent reviewed PLAN.md v1 and Claude checked its 8 findings.
Vrajesh chose the design, wrote his own check of the review, chose the counterexample, and accepted v2 before building.

- **By hand:** the documented human review is the numbered "Check of Review 1" in `PLAN.md`, including the qualified empty-listing counterexample and acceptance of v2. No personal hand recount or independent code review is claimed.
- **By recomputation:** counts and the two-day diff are recomputed by `scripts/recount_by_hand.py`, which imports nothing from `earlybird`.
- **With Claude's help:** implementation, tests, scripts, recorded runs and earlier project document drafts; contributions are listed in `SOURCES.md`.
- **By a test I wrote before reading Claude's code:** none. The initial tests were written by Claude before implementation (`review/1-red-before-code.txt`). Two missing tests were added after mutations exposed gaps (`PLAN.md`, build log item 6). The redirect test preceded its fix.

## Not checked

1. The 889 postings marked gone as `weak:budget-spent` (and 32 as `weak:no-endpoint`) were never looked up. The 10 lookups made, all 404, are a small deterministic sample, not evidence about the rest.
2. Whether Twitch's missing remembered postings represent real removals or an incomplete listing is unresolved: 53 postings were listed against 63 remembered, with 33 remembered ids absent. The drop guard left its 63 memories unchanged; all 3 lookups on it answered 404, which points toward real removals.
3. Whether any request in the live run was redirected is unknown. The runs were produced before the redirect refusal was added and were not repeated.
4. The two workers are not independent (same text, deterministic code, `earlybird/claims.py` imports `earlybird/rule.py` patterns), and the verifier shares the author's understanding of the ATS formats. No independent human implementation review is documented. The fresh plan reviewer was another Claude agent, not a different-model implementation review.
5. Sponsorship, remote and pay claims were exercised on 10 postings only: all 10 sponsorship labels were `insufficient`, no posting was remote, and the "insufficient" labels are not independently verified.
6. One live day only, 34 days after the seeded one. A second consecutive-day live run was not done, so a "yesterday vs today" diff on real data was not seen.
7. The store's lock was tested with threads in one process on Windows 11; separate processes, other operating systems and network drives were not tested.

## Not claiming

- That all 928 gone postings are confirmed closed. Only 7 have lookup-404 evidence; 921 carry weaker listing-absence evidence. Even a 404 establishes an endpoint response at that time, not permanent closure.
- That a PASS verdict proves the source listing is complete or every posting is accurate. Recounting the same raw file establishes consistency with that file.
- That the workers supply independent opinions, or that a separate verifier code path eliminates shared assumptions.
- That the saved live run exercised the redirect fix, remote-positive cases, or positive and negative sponsorship statements.
- That the seeded replay, planted-error replay or fictional injection postings were live observations.
- That the two-day diff covers consecutive live days, or that the store has been validated across processes, operating systems or network drives.
- That this agent applies, emails, messages or logs in, or that this document records a commit, push or Canvas submission.

## Why I sign

I sign for the behavior demonstrated in the saved evidence: wrong claims are caught, persistent verification failures stop the memory write, and conflicting worker writes are rejected and retried. Item 1 under "Not checked" worries me most: 889 gone claims were never looked up because the budget ran out, and another 32 had no lookup endpoint. I accept the demonstration with that limit, but I would check a posting's current source before treating a weak gone label as a reason to skip it.

## Driver's seat

| Claude should | I should | Why the judgment stays mine |
|---|---|---|
| fetch the boards, diff against memory, label every fact with its source, and say "weaker evidence" when it has only absence | decide which postings are worth acting on and whether a weaker "gone" is enough to skip one | whether a posting is worth my time depends on my goals and visa situation, which are not in any listing; a 404 or a missing row does not say that |
| write the plan check, the store and the verifier, and show the red and green runs | accept or reject the plan (v2) before anything runs, and choose the budgets and who may change them | the budgets are how much load and risk I accept on other people's sites, and the stop rules are my limits, not the code's |
| flag a suspect board and leave its memory alone | decide whether a suspect board is a real removal | the agent cannot tell a glitch from a closure; a false "gone" costs me a missed role, a false "live" costs me an application to a closed one |
| run the workers and the checks and report their limits plainly | read the limits and decide if the claims are good enough to rely on | two workers that share an author and a verifier that shares its understanding can agree and still be wrong; deciding that is enough is a judgment, not a measurement |
| refuse to apply, email, message or log in | apply, write and contact people myself | those actions speak for me and cannot be undone |

## Signed or withheld

Decision (signed): Vrajesh Mathurbhai Nasit, 12/06/2026
