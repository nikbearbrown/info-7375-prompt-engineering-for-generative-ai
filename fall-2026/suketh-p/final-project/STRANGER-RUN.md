# Stranger run

Claude Code assembled this file on 2026-12-15 from the student's message, received by 20:22 EST. The walkthrough is copied word for word. Everything outside the quote is Claude Code's, from the record named beside it.

- **Who:** a classmate of the student, not named here at the student's choice. The classmate did not help build Fine Print or the earlier agents (the student, 2026-12-13).
- **What they used:** a clean local copy at commit `2232bbc2`, this folder's README, and Python 3.13.3, as the walkthrough says.
- **When:** on 2026-12-15. The walkthrough gives no time. `2232bbc2` reached GitHub at 12:32 EST, and the student's message came at 20:22 EST.

## The walkthrough, word for word

Under the heading "walkthrough":

> I started with a clean local copy of Fine Print at commit 2232bbc2 and followed the README using Python 3.13.3. I ran the test suite first. All 383 tests passed, and all 24 checks on files carried over from the earlier project passed. I then ran the offline replay. It processed all 30 held-out postings and reproduced every saved decision.
>
> The score took a second look. The command completed successfully and printed FAIL because Fine Print matched 17 of the 19 scored labels and needed 18 to pass. Once I checked the numbers against the README, I could see that the replay had reproduced the expected result. I also ran the deliberate cases, and the check caught all six planted faults.
>
> I tried the replay again with the same run ID. Fine Print refused because the output folder already existed. I changed the ID to my-replay-2, and all 30 decisions matched again. I’d add that retry example beside the README command so a first-time reader knows which value to change.

## Where they got stuck

The walkthrough names two places:
1. **The score's FAIL.** "The score took a second look." Checking the numbers against the README showed that FAIL was the expected result.
2. **Running the replay again.** With the same run ID, Fine Print refused, because the output folder already existed. A new ID, `my-replay-2`, worked.

## What changed after it

Claude Code changed the README's "Reproduce the results" on 2026-12-15, in the commit that adds this file:
- **Beside each command, the value to change for a second run:** the run ID for the replay (`my-replay-2`) and for the deliberate cases (`my-deliberate-2`); for the score, `--run` and a new `--out` (`eval/my-report-2.md`). Before writing it, Claude Code ran all three twice in a scratch copy. Each refuses a name that already exists and exits with 1, changing nothing.
- **After the score command:** the FAIL is expected, because it is the project's held-out result.
