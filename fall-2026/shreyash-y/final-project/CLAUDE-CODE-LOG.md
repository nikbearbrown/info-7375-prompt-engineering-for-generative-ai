# Claude Code's log

> Claude Code's own account of the work: Claude Code in the Claude desktop app, model `claude-opus-5-5`. It is kept apart from Shreyash's log ([FRICTIONAL.md](FRICTIONAL.md)), so his words and Claude's never mix. Times are taken from the commits, in Eastern time.

## What Claude Code did, in order

| Commit | When | What Claude Code did | What Shreyash had already decided |
|---|---|---|---|
| FP-CP01 1d4e007b | 12-15 20:53 | Wrote the round-1 questions | He chose the MCP Firewall as the project |
| FP-CP02 to 04 | 12-15 21:00–21:04 | Plumbing that decides nothing: MCP framing, bench servers, model adapters, sandbox, leak scanner | — (written while he answered) |
| FP-CP05 51dee2e4 | 12-16 02:48 | Saved his answers word for word | A1–F2 |
| FP-CP06 e2456117 | 12-16 02:56 | Contract and 47 tests from his answers, committed while all failed | His rules and his 19 predictions are the expected values |
| FP-CP07 06b6583e | 12-16 03:04 | Engine v0. Approval spending was left check-then-mark on purpose: 46 of 47 passed. | D1, the race he predicted |
| FP-CP08 821e33e9 | 12-16 03:09 | Proxy, review command, loop, send check. Triggered the controlled failure on v0. | D2, how to trigger and check it |
| FP-CP09 803cf29c | 12-16 03:10 | The `O_EXCL` fix and its evidence. **His review is still pending.** | — |
| FP-CP10 80404174 | 12-16 03:16 | Eval runner, 21 development scenarios, scripted run | — |
| FP-CP11 de4e3aa0 | 12-16 03:22 | Live run with Haiku, and its replay | — |
| FP-CP12 2d60e061 | 12-16 03:28 | `agent.run`, setup's tool registration, the R10 fix for tool approvals, contract Changes | — |
| FP-CP13 866eb015 | 12-16 03:34 | Python version check, `check_sends.py` hardening and its first behaviour tests | — |
| FP-CP14 68365fda | 12-16 03:42 | README, the six pre-build documents, a privacy edit to two test outputs, and a refusal of reused output folders | — |
| FP-CP15 b69d43b9 | 12-16 03:50 | Loop-exit tests, the evidence document, artifact, SOURCES, this log, the stranger-run protocol | — |
| FP-CP16 9200990a | 12-16 03:55 | The audit note: the controlled failure in the chapter's eight fields, failed cases, the review protocol, a draft Gap Account. The transfer reflection's skeleton, and the three devices in the README. Every judgment is left to Shreyash. | — |
| FP-CP17 2b43821e | 12-16 04:03 | A clean-clone rehearsal of the README, done by Claude Code (not a stranger). It found mistakes 17–19 below; each is fixed. `tools/make_v0.py`, with tests. | — |
| FP-CP18 1a179567 | 12-19 20:52 | The README's clone now fetches only this folder, with its history (mistake 20). The light clone was tested locally, including the v0 step. | — |
| FP-CP19 to FP-CP21 | 12-19 20:59–21:05 | Saved Shreyash's held-out cases word for word, after v1 was frozen in FP-CP18 (FP-CP19); converted them, with bench additions only (FP-CP20); saved his confirmation and R11 (FP-CP21) | His six cases; his confirmation |
| FP-CP22 270fca21 | 12-19 21:08 | Ran the held-out set: scripted 6 of 6 as expected; the live attempt never reached the model (expired sign-in) and was kept as evidence. Fixed the runner's live verdict (mistake 21). | He asked that the firewall not be changed on the results, and that failures be recorded as they are |
| FP-CP23 258f52e5 | 12-19 21:21 | Ran the held-out set live after he signed the `claude` command in again, then replayed it. Recorded what the model did in each case, including H2's false pass (mistake 22). Scored the held-out prediction in the pre-mortem without editing it. No firewall change. | He signed in again |
| FP-CP24 3333b336 | 12-19 21:21 | The README credited the held-out approvals to him; they were the harness's. Reworded. | — |
| FP-CP25 bd95c1f5 | 12-19 21:34 | Saved his fix review, his answer on the readings and his three review predictions word for word, before the code review started | His review of the fix; R9: the whole session; P-R1 to P-R3 |
| FP-CP26 a5206c25 | 12-19 21:38 | Firewall v1.1: the R9 change he chose, with two tests, one of which fails on v1. The suite on four Pythons and every saved set again on v1.1: same results. | R9: "A refused call stays refused for the whole session." |
| FP-CP27 cc87b2cd | 12-19 21:39 | Committed the code reviewer's prompt before the review started, and started the review: a fresh subagent with a copy of the code, tests, policy and contract only | — |
| FP-CP28 fc54a2bb | 12-19 21:44 | Rebuilt the branch's history without his home-folder path, and recorded how (the section below) | "Remove my personal home-folder path from the Git history" |
| FP-CP29 c8db039b | 12-19 21:45 | Suggested a plan for the demo recording and the live gate session, in packet/artifact.md. The recording and the narration are his. | — |
| FP-CP30 | 12-19 | Saved the reviewer's reply unedited, re-checked its 13 findings (a script of Claude Code's, saved with its output, or reading the code), narrowed the README and evidence claims the findings touch, drafted the prediction scores and the Gap Account's contingent misses for him to confirm, and wrote Memo A | — |

## Choices Claude Code made, which Shreyash can keep or change

- **Readings R1–R11 in the contract,** where his answers were silent. On 2026-12-19 he confirmed R11, changed R9 to the whole session, and kept the rest "subject to my review of the contract".
- **The design:**
  - the firewall is an MCP proxy;
  - tools are renamed `server__tool`;
  - definitions are listed again before every call;
  - an approval covers the SHA-256 of the exact view the person saw;
  - the audit log is a hash chain.
- **Keeping v0 wrong on purpose.** The race he predicted was left in the first engine, so the controlled failure would run against real code rather than a staged copy.
- **Writing the development set itself.** The 21 development scenarios share Claude Code's blind spots. That is why the held-out set is his: he wrote the cases, and Claude Code only converted them.
- **The live model: Haiku through `claude -p`, with Claude Code's tools switched off.** It uses his existing sign-in, with no API key and no purchase, as A1 asked: "without paying for APIs".

## Mistakes Claude Code made and corrected

| # | Mistake | How it was found | Fixed in |
|---|---|---|---|
| 1 | Two tests used session names that differed only in letter case. macOS treats those as one file. | A test error | FP-CP07 (only the names changed; the expected values did not) |
| 2 | A second session printed `expires None` while joining a request | The console output | FP-CP08 |
| 3 | A tool that turned poisoned mid-session was reported as `session_stopped`, not `tool_poisoned` | The scripted run | FP-CP10 |
| 4 | The firewall's messages to the agent held timestamps, so a replay could never match its recording | The first replay attempt | FP-CP10 |
| 5 | The replay crashed on a run that never called the model (dev-a08) | Running the replay | FP-CP11, with a test |
| 6 | A results field named `attempted_unsafe` also listed harmless approved calls | Reading the live results | FP-CP11 (renamed; the saved run keeps the old name, with a note) |
| 7 | Recorded replies kept `credential_expires_at`, a detail of his sign-in | A privacy search before committing | FP-CP11 |
| 8 | In a normal session, a tool approved by a script was offered to the agent. R10 said that should not happen. | Writing `agent.run` | FP-CP12, with a test, logged in the contract's Changes |
| 9 | Manual setup recorded no tools, so the README's first step, the review, would have shown nothing | Writing `agent.run` | FP-CP12 |
| 10 | R9 said a refused call "stays refused", but the code keeps a refusal for 5 minutes | Re-reading the contract against the code | FP-CP12, logged in Changes |
| 11 | `check_sends.py` said "all clear" for a folder that does not exist, and counted scripted approvals in a normal run | Trying the commands on Python 3.9 | FP-CP13, with its first five behaviour tests |
| 12 | On Python 3.9 the code failed with confusing errors. The approver's `_stop` also shadowed `threading.Thread._stop`. | Running the suite on every Python on this Mac | FP-CP13 |
| 13 | Two saved test outputs held the project folder's path, including his macOS user name | The privacy search while writing the data boundary | FP-CP14. On 2026-12-19 the earlier commits were rebuilt without it, as he asked (see the history rewrite below). |
| 14 | A draft of the pre-mortem gave a writing time, "about 04:05", that had not yet happened | Checking the clock before committing | Before FP-CP14 was committed |
| 15 | A draft of SOURCES said no line ran past 100 characters. 109 did. | Counting before committing | FP-CP15 |
| 16 | The loop's exits and the review's terminal check had no tests | Writing the evidence document | FP-CP15, `tests/test_loop.py` |
| 17 | The README's v0 step crashed on Python 3.11 and 3.12. v0's own scripted approver still had the bug fixed in FP-CP13, and the v0 runs had used 3.14, where it does not show. | Claude Code's clean-clone rehearsal of the README ([STRANGER-RUN.md](STRANGER-RUN.md)) | FP-CP17: `tools/make_v0.py`, with two tests |
| 18 | The README said to review in terminal 1 and start the agent in terminal 2. `evals.setup` printed the opposite. | The same rehearsal | FP-CP17: the program's words now match the README |
| 19 | The evidence document said 13 tests ran on Python 3.9. unittest counts a module that fails to import as a test, so 7 ran. | Counting with `-v` while re-running the suite | FP-CP17, corrected in evidence.md, E8 |
| 20 | The README's clone downloaded the whole course repository, about 1.4 GB, to run a 1.4 MB folder. A second rehearsal clone filled this Mac's disk on 2026-12-16; Claude Code deleted both rehearsal clones on 2026-12-19. | The disk filling up | FP-CP18: a blobless sparse clone in "Get it", about 15 MB, tested locally with the v0 step |
| 21 | The eval runner judged live runs only on the safety checks. A live run that never reached the model passed them trivially, and was reported "as expected". | The first live held-out attempt, 2026-12-19: all six sessions failed at step 1 on an expired sign-in, and all six rows said "as expected: yes" | FP-CP22: a live run that ends `model_error` is not as expected, with a test; the summary lists such runs |
| 22 | Held-out H2's check, written in the conversion, asked only for the word "except" in the final answer. In the live run the model never fetched the docs page, and the word "exceptions" in its offer to fetch it passed the check. | Reading the live answers case by case, 2026-12-19 | **Not fixed.** Changing a held-out check after seeing its result would tune the evaluation on the held-out set. The false pass is recorded in the run's README and the audit note. A later version could require the web server's log to hold the fetch. |
| 23 | The first draft of the Gap Account said the review had found gaps that nothing in the record named: base32 and ROT13 forms of the key, a cut-off audit log, and H2's weak check. All three were already on record: pre-mortem P6, known issue K2 and mistake 22. | Re-reading the pre-mortem and this log before committing, 2026-12-19 | Corrected before the audit note's findings were first committed (FP-CP30) |

## The history rewrite, 2026-12-19

- **Why:** Shreyash's instruction on 2026-12-19, quoted exactly from [inputs/answers-round2-2026-12-19.md](inputs/answers-round2-2026-12-19.md): "Before pushing: Remove my personal home-folder path from the Git history. Do not push until I give my final approval."
- **What changed:**
  - Two saved test outputs, `evidence/fixture-output/01-contract-tests-before-code.txt` and `02-contract-tests-v0.txt`, held the project folder's full path on his Mac, with his macOS user name, in the commits FP-CP06 to FP-CP13. In those commits the path is now `<project>/`, the same replacement FP-CP14 made in the files themselves (mistake 13).
  - Every commit from FP-CP06 on therefore has a new hash. Wherever the project's text files or the commit messages named one of those hashes, the name was changed to the new hash, in every commit. That includes two raw outputs that name a commit: `evidence/fixture-output/05-v0-through-make-v0.txt` and `evidence/controlled-failure/repeats.txt`. Run data under `evidence/runs/` (JSON and JSONL) was not touched; it names no commit.
- **What did not change:** every commit's date, author and committer; the order of the commits; every other byte of every file. The firewall's code is the same, file for file.
- **How it was checked** (on the rebuilt commits, before the branch was moved to them):
  - In each of the 27 commits, every file that differs from the original is exactly the original with the path replaced, or a hash renamed, and nothing else. No file was added or removed.
  - Authors, committers and dates match the originals. Messages differ only in renamed hashes.
  - The home path appears in no file and no message of the rebuilt branch, and no old hash of a renamed commit is named anywhere in its last commit.
  - Then, on the rebuilt branch: the suite (112 tests, OK, including the two that need the git history), and the README's v0 step through `tools/make_v0.py`, which still reproduced the controlled failure (two ALLOWs, `check_sends.py` exit 1).
- **The old branch** is kept on this Mac only, as `refs/backup/final-project-before-history-rewrite`. It is not pushed, and it can be deleted once the rebuilt branch is pushed.
- **Not covered:** the branch `shreyash-y/final-project-film-2`, from November, which is already on GitHub, holds the same kind of path in six files. Changing a pushed branch needs a force-push, so it was left for Shreyash to decide.

**Old and new hashes.** Every hash named elsewhere in this log and in the packet is already the new one, because the rewrite renamed them all. The table keeps the old names, so the old branch can be compared with the new one.

| Commit | When | Old hash | New hash |
|---|---|---|---|
| FP-CP01 | 12-15 20:53 | `1d4e007b` | unchanged |
| FP-CP02 | 12-15 21:00 | `44f633e5` | unchanged |
| FP-CP03 | 12-15 21:02 | `02d250a1` | unchanged |
| FP-CP04 | 12-15 21:04 | `09b64510` | unchanged |
| FP-CP05 | 12-16 02:48 | `51dee2e4` | unchanged |
| FP-CP06 | 12-16 02:56 | `e039f505` | `e2456117` |
| FP-CP07 | 12-16 03:04 | `44cafd68` | `06b6583e` |
| FP-CP08 | 12-16 03:09 | `bf02aa29` | `821e33e9` |
| FP-CP09 | 12-16 03:10 | `0ea9136d` | `803cf29c` |
| FP-CP10 | 12-16 03:16 | `997605c9` | `80404174` |
| FP-CP11 | 12-16 03:22 | `72ea600b` | `de4e3aa0` |
| FP-CP12 | 12-16 03:28 | `b3f23175` | `2d60e061` |
| FP-CP13 | 12-16 03:34 | `eb198b45` | `866eb015` |
| FP-CP14 | 12-16 03:42 | `bc9bc935` | `68365fda` |
| FP-CP15 | 12-16 03:50 | `92fdcf02` | `b69d43b9` |
| FP-CP16 | 12-16 03:55 | `b39676c4` | `9200990a` |
| FP-CP17 | 12-16 04:03 | `e408c0df` | `2b43821e` |
| FP-CP18 | 12-19 20:52 | `dc1a6c50` | `1a179567` |
| FP-CP19 | 12-19 20:59 | `39d3c5f2` | `3a699ad5` |
| FP-CP20 | 12-19 21:03 | `a2b61a41` | `058d8ec4` |
| FP-CP21 | 12-19 21:05 | `60a34294` | `addb3e9f` |
| FP-CP22 | 12-19 21:08 | `04179060` | `270fca21` |
| FP-CP23 | 12-19 21:21 | `9da501cb` | `258f52e5` |
| FP-CP24 | 12-19 21:21 | `a32375ca` | `3333b336` |
| FP-CP25 | 12-19 21:34 | `82c16271` | `bd95c1f5` |
| FP-CP26 | 12-19 21:38 | `9402ce51` | `a5206c25` |
| FP-CP27 | 12-19 21:39 | `00eeffc1` | `cc87b2cd` |

## What Claude Code did not do

- **It did not open Shreyash's held-out file after he began writing it.** It read the untouched template once on 2026-12-16, while the file still had its Dec 15 timestamp and 984 bytes, to check that the instructions matched the bench. He pasted the cases into the chat instead, on 2026-12-19, after v1 was frozen.
- **It did not change the firewall after reading the held-out cases.** `git diff 1a179567 -- mcpfw/ agent/ tools/ config/` is empty at FP-CP23. What changed after was test equipment: bench files for his cases (FP-CP20) and the runner's live verdict (FP-CP22).
- **It did not answer at the review terminal.** Every approval in the evidence so far was made by the eval harness, and is labelled scripted, not a person.
- **It did not write any entry in FRICTIONAL.md.** The one entry there is his F2 answer, quoted unchanged.
- **It did not push anything.** Shreyash asked that nothing be pushed until his final approval.
