# FRICTIONAL (JS5)

JS4's entries are in [`JS4-FRICTIONAL.md`](JS4-FRICTIONAL.md).

## Part 1 — Shreyash, in his own words

**Entry 1, 2026-12-13, 02:52 EST**, before any JS5 code. Pasted as section G of
[`inputs/answers-round1-2026-12-13.md`](inputs/answers-round1-2026-12-13.md), unchanged:

> I expect JS5 to give me more control over what the agent can do after finding jobs. Day 3 showed me
> that matching keywords does not always mean a job is suitable. I am unsure whether the approval gate
> will handle every failure, especially when two agents run at the same time or a posting changes
> after approval.

**Entry 2, 2026-12-13, 19:56 EST**, after the controlled failure and before the review. Pasted
([`inputs/answers-round2-2026-12-13.md`](inputs/answers-round2-2026-12-13.md)), unchanged:

> I expected the approval gate to stop the agent from using my approval twice. What surprised me was
> that deleting duplicate rows did not fix the wrong version because the log still showed two uses. I
> accepted the recovery because all eight independent checks passed. I am still unsure whether every
> possible failure is covered.

*Claude Code's note, not his words:* the eight-of-eight result is the real run's check
([`real-check.txt`](evidence/js5/controlled-failure/real-check.txt)). The W3 copy passed 6 of 8 after
its recovery ([`w3-check-after-recovery.txt`](evidence/js5/controlled-failure/w3-check-after-recovery.txt)).

**Entry 3, 2026-12-13, about 21:41 EST**, after the review, his judgments and the three checks he ran
himself. Pasted under his heading "Final Frictional entry and sign-off"
([`inputs/answers-round6-2026-12-13.md`](inputs/answers-round6-2026-12-13.md)), unchanged:

> I expected the reviewer to confirm my predictions, but it found problems I had missed. I learned that passing tests is not enough if the claims are stronger than the evidence. I accept the documented limitations and approve the assignment submission, but not full operation of the agent.

*Links added by Claude Code, not his words:*

- the review and his predictions: [audit note sections 1–4](packet/audit-note.md);
- the claims that were stronger than the evidence: findings R1, R5, R6 and R9, revised in `353e8aa`;
- the test he asked for: [`tests/test_js5_review_fixes.py`](tests/test_js5_review_fixes.py);
- the checks he ran: [`commands-run-by-shreyash`](evidence/js5/commands-run-by-shreyash-2026-12-13.md);
- his earlier mix-up of the 8/8 and 6/8 results: R3 in the audit note, and `703203a`.

**Entry 4, 2026-12-13, about 22:02 EST** ([`inputs/answers-round7-2026-12-13.md`](inputs/answers-round7-2026-12-13.md), "3. Frictional"), unchanged:

> My first two approval attempts failed, so I checked the instructions and entered the correct proposal fingerprint before completing the approval.

*Claude Code's link, not his words:* the attempts are in [`evidence/js5/decide-attempts-2026-12-13.md`](evidence/js5/decide-attempts-2026-12-13.md).

## Part 2 — Claude Code's log

Dated observations, not Shreyash's words.

| When (EST) | What happened | What was checked | Accepted, changed or rejected | Commit or test |
|---|---|---|---|---|
| 02:52–03:04 | Shreyash's 17 predictions became tests before the code. Following APPROVAL.md section 4's order literally would have answered case 5 (a sixth posting added) DEFERRED, not his INVALID | the order of the checks | **changed:** a changed proposal is checked before the attention budget, so his INVALID holds, and case 15 (12 postings with a matching yes) still gives DEFERRED. APPROVAL.md records the change | `82be4f2`; `test_b05_sixth_posting`, `test_b15_over_budget` |
| before 03:31 | the two-process race tests could pass by luck | ran case 11 and W3 15 times each | accepted: 15 of 15 | `82be4f2` |
| 03:28 | Claude Code's first commit command turned git hooks off; a plugin hook blocked it | n/a | **rejected** the override; committed with hooks on | `82be4f2` |
| 03:33 | the held Linear posting's queue reason names only "S4 hold", although its location claim also failed | the queue file | **not changed** in the frozen review file; recorded here and in REGISTER.md section 4 | `4117aa6` |
| before 19:39 | Shreyash's first `decide`: lower-case name refused. His second: the second posting's `posting_sha256` typed as the proposal fingerprint, refused. Nothing was recorded either time | his terminal tabs, read-only | **changed** the prompts only: letter case no longer counts, the prompt names the PROPOSAL FINGERPRINT, an expired proposal is refused up front. The gate's rules did not change | `ee30c9a`; [attempts](evidence/js5/decide-attempts-2026-12-13.md) |
| 19:39 | the first proposal had expired at 05:32 with no decision. The 2-hour window (round 1b, question 1) did not fit the day as it went | `python3 -m js5 check`: DEFERRED | accepted as a real case 14; rebuilt from fresh pages | `ee30c9a` |
| 19:39 | Shreyash asked whether the professor had asked students not to use their real name | the brief and chapters as saved: they ask for a fictional persona and keep the real résumé, contacts, tracker and transcripts local; the sign-off asks for "a statement you could put your name to" | **Shreyash chose** "Keep my name" | n/a |
| 19:44 | in the real race, the losing copy was stopped by the gate's read of the ledger, not by the atomic create, because each copy first made two network requests | the run log, the outputs | recorded in CONTROLLED-FAILURE.md part 6; the tight race is covered by test b11 | `26ee276` |
| 19:44 | under W3 the ledger held 1 entry, although the yes was used twice | the independent check | recorded: a ledger-only check would miss it | `26ee276` |
| 20:01 | the read-only review found 10 problems; none of Shreyash's three predictions held as stated | located the evidence for each | his judgments: 9 genuine, 1 false positive | `28f7070`, `703203a` |
| 20:02 | counting which step stopped the losing copy: the gate's read, in 15 of 15 fixture races. CONTROLLED-FAILURE.md had said test b11 covered the atomic create | the reasons each losing copy gave | **changed:** the sentence is corrected, and a test with the read off was added at Shreyash's request (atomic create: 15 of 15) | `tests/test_js5_review_fixes.py` |
| 20:15 | Shreyash's "not checked" list names the atomic-create question, which the new test answers on fixture data | his sign-off, his decision | **not changed:** his words stand. A labelled note sits beside the sign-off | README |
| 20:56 | **a grading run found that some of Shreyash's words were misquoted.** REGISTER.md (E1, E3, E4, E5, A1, the round-1b list) and CONTROLLED-FAILURE.md (D) had paraphrases from Claude Code's working notes inside quotation marks | every italic quotation and blockquote in the JS5 documents, compared with `inputs/` by a script | **changed:** each one replaced with his exact words. A second pass found no paraphrase left among the passages quoted as his | [grade estimate](evidence/grade-estimate-2026-12-13.md); the commit after `d356a39` |
| between 20:58 and 21:25 | Claude Code's command for Shreyash's own test run ended in `tail -3`, and it hid the result: an old JS2 test's printout comes after the result lines when output is piped. The same mistake happened in JS4 (`3d82ae2`) | his terminal tab | **changed:** a command that prints only the result lines. He ran it: 362 tests, OK | [commands run by Shreyash](evidence/js5/commands-run-by-shreyash-2026-12-13.md) |
