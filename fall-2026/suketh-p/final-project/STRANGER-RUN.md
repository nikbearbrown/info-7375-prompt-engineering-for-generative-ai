# Stranger run

**Correction, 2026-12-17.** The walkthrough on this page did not come from the classmate's session. The student's words, received by 13:21:04 EST on 2026-12-17, copied word for word:

> I’ve recorded the participant as “a classmate”. I don’t have a record of their permission to publish a direct quote. The walkthrough currently quoted in STRANGER-RUN.md came from the separate clean-copy run, so it belongs with the reproducibility evidence in row 1.12. I’ll use row 1.13 for observations I can verify from the classmate’s session.

Claude Code assembled the rest of this page on 2026-12-15 from the student's message, received by 20:22 EST, and corrected whom it credits on 2026-12-17, from the student's later answers. The student's words are copied word for word. Everything outside the quotes is Claude Code's, from the record named beside it.

## The classmate's session

The student's words, received by 13:47:05 EST on 2026-12-17:

> I can confirm that a classmate who had no role in building Fine Print took part in the session on 15 December 2026. I scheduled it for 1 p.m. ET and made commit `2232bbc2` available. The revision they actually used, their Python version, the commands they ran, what printed and where they needed help are still unconfirmed.

- The classmate is not named, and nothing they said is quoted. They did not help build Fine Print or the earlier agents (the student, 2026-12-13).
- `2232bbc2` was on GitHub from 12:32 EST that day ([approvals/APPROVALS.md](approvals/APPROVALS.md), L1).
- [packet/evidence.md](packet/evidence.md), row 1.13, carries this. What the classmate ran and saw is not shown.

## The student's own clean clone

Not run yet. If the classmate's account is still pending on 19 December, the student will run a fresh clone themselves, the brief's fallback, and their account of it will be recorded here, apart from the classmate's session and the assistant's check.

## The separate clean-copy check

- **Who ran it:** the student's GPT-based desktop workspace assistant, through `exec_command`. In the student's words, received by 13:47:05 EST: "It used commit `2232bbc2` and Python 3.13.3. The 383 passing tests and replay results came from that run." It is reproducibility evidence, under [packet/evidence.md](packet/evidence.md), row 1.12, not a stranger run.
- **What it used:** a clean local copy at commit `2232bbc2`, this folder's README, and Python 3.13.3, as the walkthrough says.
- **When:** on 2026-12-15. The walkthrough gives no time. `2232bbc2` reached GitHub at 12:32 EST, and the student's message came at 20:22 EST.
- **Record:** no console log of the check is in this folder. What it ran and printed rests on the assistant's own walkthrough, below, which the student passed on. It started from a clean local copy, not from the README's clone commands.

### The walkthrough, word for word

Under the heading "walkthrough":

> I started with a clean local copy of Fine Print at commit 2232bbc2 and followed the README using Python 3.13.3. I ran the test suite first. All 383 tests passed, and all 24 checks on files carried over from the earlier project passed. I then ran the offline replay. It processed all 30 held-out postings and reproduced every saved decision.
>
> The score took a second look. The command completed successfully and printed FAIL because Fine Print matched 17 of the 19 scored labels and needed 18 to pass. Once I checked the numbers against the README, I could see that the replay had reproduced the expected result. I also ran the deliberate cases, and the check caught all six planted faults.
>
> I tried the replay again with the same run ID. Fine Print refused because the output folder already existed. I changed the ID to my-replay-2, and all 30 decisions matched again. I’d add that retry example beside the README command so a first-time reader knows which value to change.

### Where it got stuck

The walkthrough names two places:
1. **The score's FAIL.** "The score took a second look." Checking the numbers against the README showed that FAIL was the expected result.
2. **Running the replay again.** With the same run ID, Fine Print refused, because the output folder already existed. A new ID, `my-replay-2`, worked.

### What changed after it

Claude Code changed the README's "Reproduce the results" on 2026-12-15, in the commit that adds this file:
- **Beside each command, the value to change for a second run:** the run ID for the replay (`my-replay-2`) and for the deliberate cases (`my-deliberate-2`); for the score, `--run` and a new `--out` (`eval/my-report-2.md`). Before writing it, Claude Code ran all three twice in a scratch copy. Each refuses a name that already exists and exits with 1, changing nothing.
- **After the score command:** the FAIL is expected, because it is the project's held-out result.
