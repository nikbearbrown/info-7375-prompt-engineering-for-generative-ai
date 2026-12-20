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
| FP-CP30 f3ad898e | 12-19 21:55 | Saved the reviewer's reply unedited, re-checked its 13 findings (a script of Claude Code's, saved with its output, or reading the code), narrowed the README and evidence claims the findings touch, drafted the prediction scores and the Gap Account's contingent misses for him to confirm, and wrote Memo A | — |
| FP-CP31 e21676f9 | 12-19 22:01 | Saved his judgments of the 13 findings word for word, and put them in the audit note's findings table | All 13 genuine: 11 revise (1–7, 9, 11–13), 2 acknowledge (8, 10) |
| FP-CP32 8c41b2eb | 12-19 22:12 | Wrote 23 tests for the 11 findings he marked revise, committed while 20 of them failed on v1.1. The other 3 check that ordinary traffic still passes. | His reason for each revision, quoted over its tests |
| FP-CP33 6810b8a1 | 12-19 22:25 | Firewall v1.2: fixed the 11 so their tests pass, and also the review screen's one-line definitions (mistake 25) and the model tests' fake `claude` (mistake 24). 136 tests on four Pythons; the same decisions as v1 on every saved set. | — |
| FP-CP34 84a144bf | 12-19 22:34 | Found two holes in its own fix for finding 1 while documenting it (mistake 26), and committed two tests for them while they failed | — |
| FP-CP35 91fb5531 | 12-19 22:41 | Closed the two holes. 139 tests on four Pythons; every saved set again, the 50 saved run folders re-checked, and the controlled failure 8 times, all on this commit | — |
| FP-CP36 fe56ce00 | 12-19 22:49 | Updated the README, the packet and this log for v1.2, and saved the v1.2 runs apart from v1's. Also wrote the hidden characters in three source files as `\u` escapes, so GitHub shows no hidden-text warning: the same strings, the same tests and saved sets. | "Keep the original v1 held-out results unchanged and report any v1.2 results separately." |
| FP-CP37 87656958 | 12-20 00:37 | Saved his review of the v1.2 fixes, and his choice on the gaps found during it, word for word, before acting on them | "Approved based on the reported evidence." "Note both as known limits for now. Make sure they are clearly documented." |
| FP-CP38 904ba41b | 12-20 00:46 | Showed five of the gaps on the unchanged v1.2 code with a script (L1 to L5, [evidence/known-limits/](evidence/known-limits/README.md)), on four Pythons, and wrote all six up as known limits. Narrowed every document that said more than the code does: the README, rules 5, 9 and 11, the audit note, evidence claims 2, 6 and 15, gates, the action-surface map, the pre-mortem and Memo A. No line of the firewall changed. | "I want the remaining gaps to be clearly documented instead of claiming that the firewall is fully secure." |
| FP-CP39 7b860f19 | 12-20 00:54 | Saved his answer on the code comments word for word, before acting on it | "Correct the comments" |
| FP-CP40 b5233a6b | 12-20 00:56 | Corrected four docstrings in `mcpfw/dlp.py` and `mcpfw/gate.py` (L6), and wrote `evidence/known-limits/same_code_as_v12.py`, which shows every file in `mcpfw/` has the same code as v1.2, with a control that it catches a code change. 139 tests pass; the known-limits script still exits 0. | "Correct the comments" |
| FP-CP41 ec22793e | 12-20 02:31 | Saved his messages about his gate session word for word, before writing it up ([inputs/gate-session-2026-12-20.md](inputs/gate-session-2026-12-20.md)) | He ran the session himself, 01:03 to 01:11 EST: "I already manually completed all the gate tests, and they passed" |
| FP-CP42 cef42b88 | 12-20 02:40 | Kept his session's records the way every run is kept, with a manifest of all 44 original files, and moved the full copy out of the repository. Wrote `show_session.py`, re-ran the independent checks on the kept files (all clear), and wrote the session up as E14 and claim 12, with the README, plan, gates, data boundary, artifact, audit note, transfer reflection and SOURCES updated to match | "Preserve my original manual session logs." "Yes, write it up" |
| FP-CP43 c86c241b | 12-20 02:55 | Wrote `examples/gate-demo.sh` and `examples/gate-demo-agents.command`: the manual gate session in one command on macOS. It makes a fresh run folder, starts the review terminal, and opens a second window that plays the three scripted agents in order and names the answer each step shows. Tested with the window opening and the agent replaced by stubs, without answering the gate. No firewall code changed | "this process is to complex can we do something easy?" He will record his own session ("i will record mine") |
| FP-CP44 7250edc3 | 12-20 03:08 | Fixed the demo helper after his test run: `gate-demo.sh` now opens both windows in Terminal from any terminal (`examples/gate-demo-review.command` is new), `examples/gate-demo-place.js` moves each to its half of the screen with macOS's own measure of it, and each window tells Terminal the project folder, so its title shows `final-project`. Tested with Terminal and the placement replaced by stubs, without answering the gate; the placement itself was not seen on screen before his next test. No firewall code changed | His screenshot of the test, 2026-12-20 02:58 (mistake 37) |
| FP-CP45 ffd96249 | 12-20 15:46 | Saved his correction word for word: he ran the tests during his review of v1.2. Listed, from the chat's own record, each command he ran and its result, and updated the facts for his sign-off; his earlier item 3 is unchanged ([inputs/answers-round4-2026-12-20.md](inputs/answers-round4-2026-12-20.md#correction-he-ran-the-tests-2026-12-20)) | "i ran the test but i didnt record them" |
| FP-CP46 b0841cb9 | 12-20 16:16 | Saved his request for a grade before pushing, and his answer on what the review found, word for word, before acting on either; the scores are not recorded ([inputs/packet-review-2026-12-20.md](inputs/packet-review-2026-12-20.md)) | "grade the assignment before pushing it" |
| FP-CP47 | 12-20 | Fixed what the second review found in Claude Code's own documents (mistakes 38 to 41). Removed Claude Code's note from the top of FRICTIONAL.md, so the file holds only his words under a title and a dated heading, and said in SOURCES.md which lines are Claude Code's. Corrected lines left out of date by later work, and narrowed claims that said more than their evidence. Wrote up two gaps in the firewall's own records as known limits L7 and L8, with a script that shows both on the firewall's code (`evidence/known-limits/show_redaction_limits.py`, E15), and the workspace carried between sessions as L9. Rewrote the demo plan in `packet/artifact.md` for the one-command demo. The only change under `mcpfw/` is `audit.py`'s docstring; `same_code_as_v12.py` shows the code is still v1.2's | "Yes, fix them" (16:11 EST) |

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
- **Closing the two holes in its own fix for finding 1 before his review** (FP-CP34, FP-CP35), instead of leaving them for him to judge. They are holes in a fix he had already asked for ("The firewall should detect more forms of encoded secrets."), and each was fixed the same way: failing test first. He can ask for them to be undone.
- **Refusing URL encoding deeper than 10 layers** (STOP, as a possible secret), instead of undoing layers without a limit, which could hang the firewall, or letting it pass, which could let a secret out. He kept it on 2026-12-20: "Keep the 10-layer limit. Anything beyond that should be refused."
- **Reading his item 6 of 2026-12-20 as covering all six gaps.** He wrote "Note both as known limits" about the two gaps named in the earlier review block. Claude Code applied it, with his Gap Account line, to the four found after that block too, and fixed none of them ([inputs/answers-round4-2026-12-20.md](inputs/answers-round4-2026-12-20.md)).
- **Leaving the code comments that say more than the code (L6) as he approved them,** and asking him whether to correct them, instead of editing `mcpfw/` after his approval. He chose to correct them (FP-CP39), and they were corrected in FP-CP40, docstrings only.
- **Keeping only what every run keeps, plus a manifest, for his gate session.** The workspace and decoy copies stay out of git, as `evals/keep.py` does for every run, and `MANIFEST-original.sha256` lists all 44 original files with their SHA-256. The full original stays on his Mac, outside the repository.
- **Reading his report and the records as two kinds of evidence.** The records and checks of his session are fixture output. That he typed the answers is his own report, so it counts as human observation, and the records' name "shreyash" comes from the `LOGNAME` he set, not from an identity check.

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
| 24 | The model tests' fake `claude` command began with a `#!` line naming the Python that ran the tests. That line cannot hold a path with a space, so on Python 3.13 from a virtual environment in such a folder, 2 tests failed. | Running the suite on four Pythons for v1.2, 2026-12-19 | FP-CP33: the fake command is a `/bin/sh` script that runs Python with its path quoted |
| 25 | The review screen printed a tool's definition on one line, with `\u000a` in place of each line break, so a long definition was hard to read before approving the tool. | Writing the fix for finding 3, 2026-12-19 | FP-CP33, with `test_review_screen_prints_a_definition_line_by_line`, written with the fix |
| 26 | Its own fix for finding 1 had two holes. The decoder stopped after 2,000 encoded-looking runs in one string and passed the rest unchecked, and URL decoding still stopped after three layers. A secret after 2,500 filler runs, or under five layers of URL encoding, got ALLOW. | Reading its own fix while describing it for the audit note, 2026-12-19 | FP-CP34 (two tests, committed while failing), FP-CP35 (every run decoded; up to 10 layers undone, deeper refused) |
| 27 | The README said the controlled failure gives agent a ALLOW and agent b DENY. Which session wins changes from run to run: in the 16 runs on v1.2, agent a was refused in 9. | The v1.2 controlled-failure runs, 2026-12-19 | FP-CP36: the README says one agent gets each, either way round |
| 28 | In the chat on 2026-12-19 Claude Code told Shreyash that all 22 new tests meant to fail on v1.1 did. It was 20 of 23: three were controls written to pass. | Re-reading the saved output for this log | Corrected in its next message to him. The saved output was right all along ([08-review-finding-tests-on-v1.1.txt](evidence/fixture-output/08-review-finding-tests-on-v1.1.txt)). |
| 29 | packet/gates.md showed the gate's example view with a real right-to-left override character in it, while saying it was "exactly as the review shows it". The review has always shown that character as `\u202e`, and the raw character can reorder the text around it when the page is displayed. | Updating gates.md for v1.2, 2026-12-19 | FP-CP36: the example is now the text v1.2's `gate.render_action` printed |
| 30 | Its fix for finding 1 drops base32's last, padded block, so base32 of a secret of 8 to 19 characters is missed unless it is 10 or 15 long. The README and rule 5 said base32 was caught, with no limit. | Explaining the `dlp.py` diff to Shreyash, 2026-12-20; then the known-limits script | Not fixed: he chose to note it (L1). FP-CP38 narrowed the README, rule 5 and the packet. |
| 31 | Its fix for finding 1 searches decoded text only for the key plain, reversed, in hex, in 16-character pieces and as its random part. `dlp.py`'s comment and rule 5 said text that decodes to any of the forms (rule 5: one of them) is caught, so two encodings in a row, such as base64 of base64, were claimed and are not caught. | Writing the known-limits script, 2026-12-20 | Not fixed (L2). FP-CP38 narrowed rule 5, the README and the packet; the comment was corrected in FP-CP40 (L6). |
| 32 | The README, rule 9, the audit note's row for finding 11, evidence claim 6, gates.md and `gate.py`'s comments said every character outside plain ASCII is named under the call. Only those in the arguments are; one in a tool's or server's name is escaped but not named. | Explaining the `gate.py` diff to Shreyash, 2026-12-19 | Not fixed (L3). FP-CP38 narrowed the documents; the comments were corrected in FP-CP40 (L6). |
| 33 | Rule 11 has searched only the first 200,000 characters of each untrusted result since v1, and neither the contract nor the README said so. | Explaining the `engine.py` diff to Shreyash, 2026-12-19 | Not fixed (L4). FP-CP38 wrote the limit into rule 11, the README and the packet. |
| 34 | FP-CP35 raised URL decoding to 10 layers but left `dlp.py`'s opening comment saying "decoded up to three times". | Explaining the `dlp.py` diff to Shreyash, 2026-12-20 | Corrected at his request in FP-CP40, docstrings only; the code is the same as v1.2's (L6). |
| 35 | The first version of the known-limits script expected the independent scanner to find base64 of the key in hex. It missed it in 3 of 3 runs: the scanner decodes one layer, and does not decode the hex it is left with. | The script's own check, 2026-12-20, before its output was saved | FP-CP38: the script records what was seen (L5). |
| 36 | The driver's-seat table in `packet/transfer-reflection.md` still said three of Shreyash's steps were pending after he had done them on 2026-12-19: his answers on readings R1 to R10, his review of the controlled failure's fix, and his judgment of the review findings. | Updating the table's approvals row after his gate session, 2026-12-20 | FP-CP42: the three cells now say what he did and when, as the audit note's facts for the sign-off already did. |
| 37 | `examples/gate-demo.sh` (FP-CP43) assumed it was started in the Terminal app and turned that window into the review terminal. Started from Claude's own terminal panel, the review ran there, outside the Terminal windows a recording would show. The second window was not moved to the right half: the escape code it used to move the window did not place it, and the agent window stayed near the middle of the screen. Its title showed the Mac's user name, the name of the home folder Terminal starts in. | Shreyash's test run before recording, 2026-12-20 02:58, from his screenshot | FP-CP44 |
| 38 | FRICTIONAL.md's opening lines, written by Claude Code, said "Nothing in this file was written by Claude". The title, that note, the entry's heading and its source line were all Claude Code's. | The second review, 2026-12-20 | FP-CP47: the note and the source line are gone. The file holds his words under a title and a dated heading, and SOURCES.md says those two are Claude Code's and where entry 1 comes from. |
| 39 | Lines left out of date by later work. Evidence claim 6 and the note under the claims still said no person had used the review terminal, after his session of 2026-12-20 (E14). The brief said his decision "is recorded" before he had written it. The README said every result except the code review's ran on v1, though the known limits and his session ran on v1.2's code. The transfer reflection counted 48 contract tests (47 at first, 50 now). The dev-live run's README named rule 4 where the rule for a secret in a call's arguments is rule 5. SOURCES.md left out 2026-12-20, and the data boundary called the repository public before anything was pushed. | The second review, 2026-12-20 | FP-CP47 |
| 40 | Claims that said more than their evidence: that the rules were written "before any firewall code existed" (the plumbing existed; the decision code did not); that an injected instruction "cannot persist" into the next session (the workspace persists between sessions; now L9, not run); that "the check, not the model" decides a task is done (for six of the nine harmless tasks the check only looks for keywords in the model's answer); that the loop tests reach "each exit" (they reach six of eight); that live dev-a06 was "reported correctly" (it has no check); what needs the network (in a sparse clone, git fetches v0's files; the project itself makes no network calls); that nothing can approve on his behalf (a program running as his user could write an answer file); the action-surface map's list of secret forms, which was v1.1's; and the demo plan's claim that a session would end `done_verified` (sessions started with `agent.run` have no check, so they end `done_unverified`). | The second review, 2026-12-20 | FP-CP47 |
| 41 | Rule 15 and `audit.py`'s docstring said secrets never reach the audit log, and the data boundary said a request carrying a secret never reaches the gate. The redaction replaces only the forms the matcher lists in advance: a key in ROT13, in base32, fully percent-encoded or with a hyphen between its characters is stopped but logged as it was sent (L7). A form the matcher misses (L1, L2) is not stopped, so it reaches the gate and is kept in the request file and the audit log (L8). | The second review's probes, 2026-12-20; Claude Code reproduced both before reporting them | Not fixed in the code. Claude Code proposed writing them up as known limits, as he chose for L1 to L6, and he answered "Yes, fix them". FP-CP47 narrowed rule 15, the docstring (a comment only) and the data boundary, and shows both gaps on the firewall's code (E15). |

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
- **It did not change the firewall because of the held-out cases.** `git diff 1a179567 -- mcpfw/ agent/ tools/ config/` is empty at FP-CP23, after both held-out runs. What changed before then was test equipment: bench files for his cases (FP-CP20) and the runner's live verdict (FP-CP22). The firewall changed later for two other reasons: v1.1 for his R9 choice (FP-CP26), and v1.2 for the review findings he marked revise (FP-CP33, FP-CP35). The held-out results of record stay v1's.
- **It did not change H2's check or any other held-out scenario after the review.** Finding 10 names that weakness, and he chose to acknowledge it.
- **It did not fix the gaps found after v1.2.** He chose to note them as known limits. `git diff 91fb5531 -- mcpfw/` is empty at FP-CP38. At his request it then corrected four docstrings in `mcpfw/dlp.py` and `mcpfw/gate.py` (L6, FP-CP40); `evidence/known-limits/same_code_as_v12.py` shows the code is still v1.2's.
- **It did not change his words about what he checked.** His item 3 of 2026-12-20 says he had not run the tests himself. The commands that ran from his side of the chat during his review are listed next to his words, not in place of them. When he said later that day that he had run them ("i ran the test but i didnt record them"), his correction was added next to item 3, and item 3 was left as he wrote it (FP-CP45).
- **It did not answer at the review terminal, or type in either of his terminals.** The approvals in evaluation runs were made by the eval harness, and are labelled scripted. Those in his session of 2026-12-20 were his, by his own report.
- **It did not make an automated recording of his session.** He asked for one, then said "wait" before anything was built, and chose to redo the session himself and record it with his own voice.
- **It did not write any entry in FRICTIONAL.md.** The one entry there is his F2 answer, quoted unchanged. Its own note at the top, which wrongly said Claude wrote none of the file, was removed in FP-CP47 (mistake 38).
- **It did not record a grade.** When he asked for a grade before pushing, two read-only subagents scored the project against the rubric. The scores went to him in the chat only; no file in the repository holds them.
- **It did not push anything.** Shreyash asked that nothing be pushed until his final approval.
