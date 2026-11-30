# Sign-off and driver's seat: Job-Search Agent 4

_Claude Code drafted options for these lines at my request. I chose one for each and edited it (SOURCES.md)._

> **STATUS: DRAFT, waiting for Mayank.** Pick A or B on each line, or write your own. The labels are removed after you choose.

## Sign-off

**Checked** (properties, and the tests that check them)
- The sponsorship check rejects the hedged-boilerplate misreading from review C1: `tests/test_checks.py::test_c1_hedged_boilerplate_does_not_support_sponsors`.
- A stale write is rejected and logged, and across two OS processes only one writer wins: `test_stale_write_rejected_and_logged`, `test_two_processes_exactly_one_wins`.
- Without the version check the other board is lost, and with it both survive: `test_wrong_version_last_writer_wins_loses_the_other_board`, `test_p1_stale_write_rejected_then_re_merged_all_boards_kept`, and on real data `runs/*P1-SANDBOX`.
- A planted summary number fails the check: `test_summary_check_passes_and_catches_a_planted_number`, and on real data `runs/planted/summary-check-PLANTED.json`.
- The plan is acyclic but refuses to run when it is not runnable: `tests/test_plan.py::test_acyclic_but_not_runnable`.
- Posting text is kept as data: `test_injection_is_stored_as_a_string_under_data`.
- Every PLAN §3 edge passes on both runs (`verify-run`), and the memory chain's parent hashes match (`review/run-review-commands.sh` §10).

**How**
- **A.** By hand: my verdicts on the 14 review criticisms, the plan approval, and my labels on 10 claims (`labels/hand-check-sheet.md`). By recomputation: the summary check, `verify-run` and the review commands, which I ran in my own terminal (`review/run-by-mayank.txt`). With Claude's help: Claude Code wrote all the code and every test, and Claude Haiku 5.5 wrote the claims. No test was written by me before I read Claude's code.
- **B.** Same as A, but add: "I wrote one test myself before reading the checker: `tests/test_mine.py`." (Only if you write it; there's a 5-minute template on request.)

**Not checked**
- Whether what the employer says is true. A planted employer-voice lie ("Visa sponsorship is available for this role") passed every check (P2 case B).
- What a sentence in the narration *means*. The summary check compares numbers only: "W-GH … wrote 2 memory versions" passed, though 2 is a version number.
- Notion liveness, independently. Ashby has no per-posting endpoint on my allow-list, so "gone" there is a second fetch of the same list.
- Claims outside the 30-posting sample per day, including about 47 kept Anthropic postings on each day.
- Formats the checker has no rule for. The runs' v0.2 checker was wrong on "4,615 USD", "€110.896" and "not currently able to sponsor". The v0.3 fix (PLAN §10) corrects these on the recheck of the saved claims (`runs/recheck-v0.3/`), but not on a run: day 3 will be the first. Pay period isn't checked. A malformed amount ("€132,82") is still read as 132.
- Remote status where the employer's metadata and text disagree (13 cases).
- More than two writers, or a lock file on a network filesystem.

**Not claiming**
- **A.** That any posting suits Priya, or that an employer's sponsorship sentence is a promise. Day 1 is a replay, not a live fetch, so the "two days" are one live day plus a replay. No miss rate. Not "safe against injection": only that posting text is never used as an instruction by my code.
- **B.** A shorter version: no fit for Priya; day 1 is a replay; no miss rate; injection-resistance only for my code, not for what an employer chooses to write.

**Signed or withheld:** ______________ (name, date)

## Driver's seat

| Task | Claude should | I should |
|---|---|---|
| The plan | draft it from my decisions; review it as a first reviewer, read-only; check each criticism against the files | choose the ★ options; give a verdict on each criticism; pick the counterexample; approve, or not |
| The claims | read each sampled posting and state the four claims with a verbatim quote | never let a claim become a fact without a check |
| The checks | write them, run them, and show where they disagree with Claude | decide who is right when they disagree (the hand-check), and decide whether to change a checker (E1) |
| Memory and the two watchers | enforce the version rule; reread and re-merge; refuse when unsure | choose which failure to trigger; read the day's memory diff |
| **Which check counts as independent** | suggest it in EVIDENCE-MATRIX | **decide it** |
| Whether a posting is worth Priya's time | never decide it | decide it |

**Why deciding independence stays mine**
- **A.** Claude wrote the generator's prompt *and* the checker's rules, so it can't be the one to say the two are independent. The independence decision is a judgment about shared assumptions: the same text, the same employer, the same author of both sides. Day 1 showed the checker "fails differently" and still gets things wrong. Someone outside both has to own that call.
- **B.** A check counts as independent only if its failure doesn't share a cause with the claim. Seeing that needs knowledge the files don't hold: who wrote the rules, what the employer's form does, what Priya actually needs. That knowledge is mine to hold and mine to answer for.
