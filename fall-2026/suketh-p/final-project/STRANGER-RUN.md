# Stranger run

**Correction, 2026-12-17.** The walkthrough on this page did not come from the classmate's session. The student's words, received by 13:21:04 EST on 2026-12-17, copied word for word:

> I’ve recorded the participant as “a classmate”. I don’t have a record of their permission to publish a direct quote. The walkthrough currently quoted in STRANGER-RUN.md came from the separate clean-copy run, so it belongs with the reproducibility evidence in row 1.12. I’ll use row 1.13 for observations I can verify from the classmate’s session.

Claude Code assembled the rest of this page on 2026-12-15 from the student's message, received by 20:22 EST, and corrected whom it credits on 2026-12-17, from the student's later answers. On 2026-12-18 it added the student's own clean clone, from their message received by 11:54 EST, the student's sentence for what it shows, from their review received by 12:43 EST, and their status of the classmate's session, received by 13:31 EST. The student's words are copied word for word. Everything outside the quotes is Claude Code's, from the record named beside it.

## The classmate's session

The student's words, received by 13:47:05 EST on 2026-12-17:

> I can confirm that a classmate who had no role in building Fine Print took part in the session on 15 December 2026. I scheduled it for 1 p.m. ET and made commit `2232bbc2` available. The revision they actually used, their Python version, the commands they ran, what printed and where they needed help are still unconfirmed.

Their status of it, received by 13:31 EST on 2026-12-18:

> Use my 18 December clean-clone run as the fallback in row 1.14. I can confirm that my classmate took part on 15 December. Their OS, Python version, checkout, commands, results and permission to paraphrase are still pending.

- The classmate is not named, and nothing they said is quoted or paraphrased. They did not help build Fine Print or the earlier agents (the student, 2026-12-13).
- `2232bbc2` was on GitHub from 12:32 EST that day ([approvals/APPROVALS.md](approvals/APPROVALS.md), L1).
- [packet/evidence.md](packet/evidence.md), row 1.13, carries this. What the classmate ran and saw is not shown.

## The student's own clean clone

The brief's fallback, because the classmate's account of their run is still pending. The student helped build Fine Print, so this is not a stranger run. Their words, received by 11:54 EST on 2026-12-18, under their heading "Stranger Run - my clean-clone fallback":

> I could confirm that my classmate took part on 15 December. With their run details still pending, I tested Fine Print myself from a fresh GitHub clone on 18 December 2026 at 11:45 a.m. EST. I used macOS 27.0.1, Python 3.12.7 and commit 5712b865ebaf16e13a0be58bb2b9c8d4a868da68.
>
> I ran the public checks first. All 454 tests and 24 carried-file checks passed. The packet validator reported structurally complete: yes. The link checker confirmed 342 links with zero issues and left seven unopened. Six pointed to commits outside the shallow clone, and one was an external web link. The simulated replay reproduced all three decisions.
>
> I then extracted the local evidence bundle into the clone and verified all 141 files. The held-out replay reproduced all 30 decisions. The scorer printed the expected FAIL: 17 of 19 scored rows agree (18 needed). The deliberate check caught all six planted faults. For the real readings, three cases were handled, one was missed and two remained unverified.
>
> I got through the commands without needing to change them and saved the full terminal output. The scoring line is worth calling out for the next reader. The replay completed successfully and reproduced the original held-out result, which fell one agreement short of the threshold.

- **The terminal output:** [evidence/stranger-run/2026-12-18-student-clean-clone.txt](evidence/stranger-run/2026-12-18-student-clean-clone.txt), the file the student saved, copied byte for byte: 47,907 bytes, 428 lines, SHA-256 `a89571225d96a52792024a89adcc010ec7a103bb1f512311a586659d788f51e9`. It is a shell trace: bash printed each command after `+ `, then the command's output. Its first lines print 2026-12-18 11:45:36 EST, macOS 27.0.1 and Python 3.12.7. The trace was turned off for the bundle's extraction (lines 408 and 409), so that one command is not shown.
- **Claude Code's check, 2026-12-18:** each number in the student's account is in the log. After the README's clone commands, as written, `git rev-parse HEAD` printed `5712b865ebaf16e13a0be58bb2b9c8d4a868da68`. Then four of the six checks under "Check it": the tests (`Ran 454 tests`, `OK`), the carried files (`24 of 24 checks passed`), the packet's documents (`structurally complete: yes`) and its links (`links: 342 confirmed, 0 issues, 7 not opened`). The seven not opened are six links pinned to two commits that a shallow clone lacks, `8e244c3c` and `74da159c`, and the pull request page, as the README says. Then the SIMULATED replay (3 replayed, `same decisions: yes`). With the bundle extracted: its check (`bundle: 141 of 141 files in place and matching`) and the three commands under "Reproduce the results": the held-out replay (30 replayed, `same decisions: yes`), the score (`FAIL: 17 of 19 scored rows agree (18 needed)`) and the deliberate cases (`6 of 6 planted faults caught; handled by the real reading: 3 yes, 1 no, 2 not known`). Each printed what the README says it should. Not in the log: the other two checks under "Check it", of the redacted replies (`scripts/redact_replies.py --check`) and of the SIMULATED fixture (`scripts/make_simulated_replay.py --check`). The student's account does not mention them.
- **Where they got stuck:** nowhere, in their words: "I got through the commands without needing to change them". They point the next reader to the score's line. The README already says, after the score command: "That FAIL is expected: it is this project's held-out result, so seeing it means the replay reproduced it."
- **What changed after it:** nothing. No command needed changing.
- **What it shows,** in the student's words, received by 12:43 EST: "The README commands recorded in the log ran as written from a fresh GitHub clone." It does not show that someone who did not help build Fine Print can follow them: the classmate's account would show that. It ran at the release commit, `5712b865`, on macOS 27.0.1 with Python 3.12.7. The commits after it change no file under `fineprint/`, `jobwatch/`, `scripts/`, `checks/` or `tests/`, and none of the README's commands. Claude Code's two clones of the same commit from GitHub, at 09:49 EST that day, printed the same results for the steps both ran, and also ran the two checks the student's log lacks ([without the bundle](evidence/test-runs/2026-12-18-github-clone-public.txt), [with it](evidence/test-runs/2026-12-18-github-clone-with-bundle.txt)). Their text is not identical to the student's: the suite's time differs (7.778 s in Claude Code's log without the bundle, 7.521 s in the student's), Claude Code cut three checks' output short with `| tail`, and each of its replays gave `--run-id` before `--split`.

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
