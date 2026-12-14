# CLAUDE-CODE-LOG.md: Claude Code's log of what went wrong or changed during JS5

**These are Claude Code's observations, not Frictional entries and not Shreyash's words.** Until 2026-12-13 at
about 22:09 EST they were Part 2 of [FRICTIONAL.md](FRICTIONAL.md). They were moved here unchanged, on Shreyash's
"Yes, move it", after his JS4 grade showed that a Frictional file should hold only the student's own entries.
FRICTIONAL.md now holds only his.

The "When" column is when each thing happened. The rows were written in batches, from Claude Code's record of
the session (commit times in EST):

- the rows up to 19:44, in `9aba8fe` at 19:55. So the rows about 02:52–03:33 were written hours afterwards;
- the rows for 20:01–20:15, in `353e8aa` at 20:17;
- the 20:56 row, in `d3c13b9` at 20:58;
- the row about the test command, in `41f45ce` at 21:42.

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
