# Audit note and Gap Account

## 1. My prediction of what a reviewer will find (written before any review)

My own words, typed in chat on 2026-12-13 shortly before 14:24 ET (the time of the commit that added this text) and pasted verbatim by Claude Code. Committed
before the reviewer was asked anything.

I expect the reviewer to identify:

* Conflicting location fields passing the filter.
* Missing enforcement of explicit sponsorship restrictions.
* Overly restrictive filtering of Engineer II positions.
* Limited recovery testing, since the controlled failure covers only one simulated 404 scenario.

## 2. The review

Claude (`claude-opus-5-5`, a fresh headless call with read-only tools) reviewed a copy of this folder at commit
`11ab4839`, without this file, on 2026-12-13 19:24:59–19:28:26 UTC. Its 15 findings, F1–F15, are saved unchanged
in [review/2026-12-13-claude-review/reply.md](../review/2026-12-13-claude-review/reply.md), with the prompt and
command. No classmate or TA reviewed this folder.

## 3. My rulings on each finding

My words, typed in chat on 2026-12-13 shortly before 14:31 ET and pasted verbatim by Claude Code, after reading
the review. Claude Code had given me a one-line summary of each finding and one fact (F10: the change demo was
committed after the reviewed commit).

| Finding | Ruling  | Reason and decision                                                                                                                                                                                    |
| ------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| F1      | Genuine | A failed live check must invalidate the existing approval. **Fix now.**                                                                                                                                |
| F2      | Genuine | The liveness limit conflicts with my five-posting review budget. Support up to five within the request budget and defer anything unchecked. **Fix now.**                                               |
| F3      | Genuine | Explicit sponsorship restrictions should block approval, while unknown sponsorship should trigger an escalation flag. **Fix now.**                                                                     |
| F4      | Genuine | Evidence files could change without invalidating approval. Include all gate-critical inputs in the integrity checks. **Fix now.**                                                                      |
| F5      | Genuine | Showing the same proposal again should not extend its expiry. **Fix now.**                                                                                                                             |
| F6      | Genuine | Both the approved date and board scope must be enforced. **Fix now.**                                                                                                                                  |
| F7      | Genuine | Tests should verify actual behavior rather than give misleading confidence. **Fix now.**                                                                                                               |
| F8      | Genuine | The evaluation should be self-contained and distinguish agent decisions from script-level exclusions. **Fix now.**                                                                                     |
| F9      | Genuine | The documentation overstates independence. The fresh request is separate, but the gate still reads shared records. **Fix now.**                                                                        |
| F10     | Genuine | The planted demo demonstrates a simulated change, not a real posting changing. Reference the newer demo and **leave live change verification as a known gap.**                                         |
| F11     | Genuine | My register contradicts G2. Unknown sponsorship can be reported, but eligibility cannot be confirmed without human review. **Fix now.**                                                                |
| F12     | Genuine | The approval record does not independently authenticate me. Disclose that Claude executed the commands and that ChatGPT helped draft the statements. **Leave authentication as a known gap.**          |
| F13     | Genuine | The evaluation lacks salary manipulation coverage and mixes different rejection mechanisms. Add the missing case and report separate results without overwriting the original evaluation. **Fix now.** |
| F14     | Genuine | The register needs clearer classifications, retention periods, complete file coverage and a defined contest process. **Fix now.**                                                                      |
| F15     | Genuine | The README misstates the starting memory, and not observed does not necessarily mean closed. **Fix now.**                                                                                              |

Preserve the original supervised run, evaluation results and reviewer findings. Record all corrections separately and rerun the affected tests and evaluations so the original failures remain visible.

**Correction to my F12 ruling** (my words, typed in chat on 2026-12-13 after Claude Code pointed out that F12
contradicted my answer that every text listed in SOURCES.md was mine alone; pasted verbatim, the ruling above is left
unchanged):

> Yes please correct it i wrote it not chatgpt

So the F12 disclosure is: Claude Code ran both `approve` commands at my instruction; the two approval statements
were written by me, not by ChatGPT. Authentication stays a known gap.

**My decision on the R5 mismatch** (my words, typed in chat on 2026-12-13 shortly before 14:50 ET, after Claude
Code pointed out that my new R5 describes a stop the agent did not make for P1):

> R5 mismatch: I want conflicting location fields to trigger a deferral instead of allowing the agent to keep the posting. Fix this and rerun the evaluation separately, preserving both previous results.

## 4. Corrections

Each fix has its own commit; the original run, approval, trigger, evaluation and review records are unchanged.
Code fixes were written by Claude Code (F1–F8 and F13 by a Claude Code subagent; F9 by Claude Code), each
following my ruling. Tests after all code fixes, including the R5 decision: 73, OK on Python 3.9.6 and 3.12 (Claude Code's run).

| Finding | Fix | Commit |
|---|---|---|
| F1 | a release attempt uses up the approval; a failed check cancels it | `ce32c952` |
| F2 | kept postings rechecked first, up to five within the liveness budget; unchecked ones deferred | `08d857c7` |
| F3 | an explicit sponsorship restriction refuses the posting (fixed phrase list); unknown sponsorship escalates | `0f6c6078` |
| F4 | `show` hashes every gate-critical run file; `approve`/`release` refuse if one changed | `55430ab3` |
| F5 | the 30-minute window runs from the first `show` | `e936e08d` |
| F6 | scope enforces the two boards as well as the date | `931cc13d` |
| F7 | the two misleading tests now fail for the reason they name; P1 test matches the real posting | `bcb68dae` |
| F8, F13 | `eval2`: self-contained (E4 evidence copied in), real gate rule, separate rates, PLANTED salary case P4 | `6eb66103`; my P4 label `2c5838d5`; result [eval/RESULT-v2.md](../eval/RESULT-v2.md) `c826b77c` |
| F9 | trigger counts "caught" only for a block by the availability recheck; files compared by hash; record corrected | `74949cfe`, `24d33f03` |
| F10 | record points to the PLANTED change demo; live change remains a known gap | `5b502dcf` |
| F11, F14 | REGISTER.md version 2 (my words), version 1 kept | `07ababa0` |
| F12 | known gap; my correction above | `d7c858ae` |
| F15 | my Frictional correction `07ababa0`; README rewritten by Claude Code | see README history |
| R5 mismatch | my decision above: conflicting location fields defer the posting; [eval/RESULT-v3.md](../eval/RESULT-v3.md) | `6f7353a0`, `f9f30a13` |

## 5. Gap Account

My own words, typed in chat on 2026-12-13 shortly before 14:50 ET and pasted verbatim by Claude Code.

> A reviewer reading the files can identify code weaknesses, inconsistent rules and unsupported claims, but cannot independently establish whether an employer is actually hiring, whether sponsorship is available or whether I personally understood every decision. It also cannot guarantee that the agent will behave correctly in situations we haven't tested.

### Addition, after the typed approval

My own words, typed in chat on 2026-12-13 shortly before 18:12 ET and pasted verbatim by Claude Code.

> The final interactive approval took 125.8 seconds after the prompt. A reviewer can verify the recorded duration but cannot establish how much of that time I spent reading, what I understood or whether I considered every risk. A terminal record demonstrates an interaction, not the quality of human judgment.

Record: the `approved` event at 23:05:41Z in [approvals/gate-log.jsonl](../approvals/gate-log.jsonl) (`seconds_from_prompt_to_APPROVE`).

### Second addition, after Claude Code asked whether any ruling should now be downgraded

My own words, typed in chat on 2026-12-13 shortly before 19:36 ET and pasted verbatim by Claude Code.

> I would keep my original rulings because they identified genuine weaknesses at the reviewed commit. One remaining gap is that the reviewer can verify recorded approval timestamps and terminal interactions but cannot establish whether I understood every posting before approving it. Execution evidence and understanding are different things.
