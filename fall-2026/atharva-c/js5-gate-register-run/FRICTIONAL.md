# FRICTIONAL.md — JS5

## In my own words

**2026-12-07, batch 1 review.** Opened all 8 postings and approved. About 25 minutes (estimated); nothing differed from what the agent showed.

**2026-12-07, verify v1.4 fix (`1b27160`).** My ruling: accept with reservation — the cross-run recount logic is right, keeps the original WITHHELD verify.json intact, and passed 151/151 on real data, though P8 trusting reverify-v1.4.json by filename without provenance or run-hash verification remains a known limit.

**2026-12-11, finding-4 prediction and trigger.** Writing the prediction before running the test forced me to commit to how I thought the fingerprint worked instead of explaining it away after seeing the output. What surprised me was that P10 actually caught the "not stated" authorization against the citizenship requirement in Run A, while the approval fingerprint itself never noticed --persona changed between runs—and Run B only stopped because the created-at setup mistake left five items without rechecks for P9. Running commands from the parent INFO7375 folder instead of inside js5-gate-register-run also tripped me up again with module and git path errors.

## Session record (written by Claude, Opus 5.5, 2026-12-06/07; kept and labeled, not my words)

Each entry: what happened → what was checked or changed → where to see it.

1. **Starting point.** Claude read the JS4 code and saved data before writing anything. It found that `robinhood:8385931` and `robinhood:8355577`, both on my JS4 Nov 30 shortlist, say "restricted to US citizens or lawful permanent residents". JS4's sponsorship pattern never looks for "citizen". → This became the authorization rows of the evaluation set and `agent/screen.py`. → `APPROVAL.md` results.
2. **Branch.** Claude proposed a new branch with the app's branch prompt. I declined the prompt and asked what to do next. Claude laid out the plan and asked again, and I chose a new `js5-gate-register-run` branch.
3. **Order.** `APPROVAL.md` was committed in `f223640` before any gate code. The 31 gate tests were committed in `3ef9edf` and failed on import before `d44f6b1` added the code. The first commit message for the tests said "23 tests". Claude counted 31 and amended the message before any later commit.
4. **A patch that silently did not apply.** The `PAUSE` check for `run.py` sat in the same shell line as a `grep -c` that matched nothing and exited 1, so `&&` skipped the patch. The new test `test_run_refuses_to_start_when_paused` failed, which is how it was found. Claude reapplied it.
5. **Demo target.** The first demo target, `affirm:8017340003`, was in batch 2, not batch 1. Filter v1.2 ranks the Engineer II postings above Engineer I. Claude changed the target to `affirm:8016866003` and did not change the ranking.
6. **The live run was WITHHELD.** At 04:54 UTC on Dec 7, a posting that was 404 on Nov 30 (`affirm:8012584003`) was back on the list. JS4's verifier could not recount a relisting by design. Claude committed the run and the refusal as they were (`f7e8c9c`), then tests from the real files (`40d7375`, failing), then the fix (`1b27160`). The fix writes `reverify-v1.4.json` next to the original `verify.json` rather than over it. **Not yet reviewed by me.**
7. **A gate rule changed after the trigger.** P9 v1.0 ignored rechecks made after expiry, so on the expired Nov 30 list it could not report what had changed. Changed to v1.1 and logged in `APPROVAL.md` (changes after the runs).
8. **The prediction was wrong.** "At least one of the 14 is gone or changed": all 14 were live and unchanged. Claude recorded it as wrong and explained the biased basis (the November 404s came from postings that had already dropped off the list).
9. **A misleading label.** The gate printed "SIMULATED APPROVAL ACCEPTED" even on refusals. Claude reworded it to "judged only because of --accept-simulated".
10. **The orphan claim.** The final-report draft said "every shortlisted job on Dec 7 was live when proposed". The claim graph found no record for it (4 were never checked, and only batch 1 was rechecked). Committed with the orphan (`8305b85`), then removed (`8bd85f6`).
11. **The link checker passed claims it never parsed.** Three `says:` phrases contained escaped quotes, which the pattern skipped, so those links "passed" with no check. Found when counting notes per file. The checker now fails any note it cannot parse (`tests/test_packet_tools.py::LinkCheck::test_unparsed_says_note_fails_instead_of_passing_silently`).
12. **Size.** `out/gate-demo/run-edited/` is a 7.5 MB copy of the Nov 30 run with one planted edit. It was kept so the demo can be re-run and inspected, at the cost of repository size.

13. **The review found a real hole.** A fresh Claude subagent showed that the gate never compared the proposal's stored items with the raw rebuild. A doctored URL or pay figure could ride on a true fingerprint into `approved/`. Test first (`3d3ae25`), then gate v1.2. It also found that pause did not stop the recheck's GETs (fixed), that the backdated proposal was unlabeled (labeled), and that P9 changed in the same commit as the trigger (admitted in `CONTROLLED_FAILURE.md`). Finding 4 (persona not bound) was left unfixed on purpose. All nine are in `AUDIT_NOTE.md`, awaiting my rulings.
14. **The finding-4 slot (2026-12-11).** I asked Claude to set up a second controlled failure whose prediction is mine. Claude added the synthetic US-citizen persona (`out/finding4/persona-us-citizen.json`), the empty prediction slot and the trigger commands in `CONTROLLED_FAILURE.md`. It checked the four commands in a throwaway copy outside the repository, looking only for errors (0 tracebacks; both gate runs printed a decision), and deleted the copy. It did not read the decisions, and nothing was written to this folder's `out/run-*` or `approvals/`.
15. **Claude's setup error in the finding-4 trigger (2026-12-11).** Claude chose `--created-at 2026-12-07T04:55:00Z` so that the 04:55 recheck would count, but it did not check the per-row times. The first four rows are at 04:54:57–59, so they predate the simulated proposal and P9 deferred them in both runs. It was found by comparing the gate output with the recheck file. It does not change the P10 difference between runs A and B. Recorded in `CONTROLLED_FAILURE.md`.

## Still open

*Updated 2026-12-11.*

- Batches 2 and 3 of Dec 7 were never reviewed; batch 1 is the only real approval (2026-12-07, gate `APPROVED` 05:57:41 UTC).
- Reviewer finding 4 (persona not in the fingerprint) is left as a stated limit, not fixed (`CONTROLLED_FAILURE.md`, 2026-12-11).
- P8 trusts `reverify-v1.4.json` by file name, without provenance (my reservation on verify v1.4).
- Done since the first version of this list: my review of verify v1.4 (12-07), my rulings on the findings, my decision and my transfer reflection (12-11).
