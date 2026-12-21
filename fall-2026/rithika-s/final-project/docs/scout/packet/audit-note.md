Drafted by Claude (Claude Code, 2026-12-17) from Rithika's notes and committed evidence; reviewed by Rithika: 2026-12-20.

# Audit note: ARL Scout

## 1. Predictions before the critique
Written by Rithika and committed in 74ac96c, before the reviewer ran ([PREDICTIONS.md](../../../evidence/scout/audit/PREDICTIONS.md)). As committed:

> I expect the reviewer to find a boundary case in v2's corroboration logic that the tests miss, such as two entries from the same retriever counting toward the two-retriever requirement or a result ranked 11th counting toward the top 10. I also expect the reviewer to flag wording that treats a citation missing from the sparse qrels as proof that the passage was irrelevant. For the gate, I expect the checks for stale approvals and writes outside the run folder to hold. For the untrusted-content scanner, I expect the reviewer to independently identify the known limitation that an instruction can slip through if it avoids the phrases the scanner checks.

| Prediction | What the review returned |
|---|---|
| A v2 corroboration boundary case the tests miss (same retriever twice; rank 11) | **Not found.** The review reported no corroboration boundary finding. Both cases have tests (`test_same_retriever_twice_counts_once`, `test_top_10_boundary` in `tests/scout/test_scout_v2.py`). |
| Wording that treats a citation missing from the sparse qrels as irrelevant | **Not found.** The review did not mention qrels. Its reporting findings (#8, #9) were about budget exits counted as abstentions, one-query differences called "Borne out", and a violation count that could not fail. |
| Stale-approval and outside-the-run checks hold | **Partly.** No escape outside the run folder was reported. But the review found that an approved write could overwrite the run's own records inside the folder (#1); that an automatic approver was accepted at the dispatcher (#2); and that the stale-approval check could not be triggered from the CLI, and the trace hash was never rechecked (#4). |
| The scanner's known limit (an instruction that avoids the trigger phrases) | **Partly.** The review cited the already-recorded P5 gap rather than finding it independently. It found new bypasses that still use trigger words: whitespace, extra words, `write-brief`, `..\`, URL-encoding, zero-width characters (#5). |

## 2. The reviewer and its findings
- **Reviewer:** a separate `claude -p` process (Claude Code 2.1.332), limited to Read, Grep and Glob (`--disallowedTools "Bash,Edit,Write"`). It ran on 2026-12-17 from 12:38:35 to 12:41:47 EST at 74ac96c.
- The working tree was clean afterwards.
- It was told to skip `evidence/scout/audit/`; that was by instruction only, not enforced.
- Output, as received: [reviewer_output_2026-12-17.txt](../../../evidence/scout/audit/reviewer_output_2026-12-17.txt). Its judgments are Claude's, dated 2026-12-17.

Each finding was checked by Claude Code against the code, and four by reproduction. Rithika judged each one. Full table: [FINDINGS.md](../../../evidence/scout/audit/FINDINGS.md).

| # | Finding (short) | Rithika's verdict | Resolution |
|---|---|---|---|
| 1 | An approved write could target any file inside the run folder | genuine | fixed (f6474d3): brief.md only |
| 2 | Dispatcher accepted an automatic or unrecorded approval | genuine | fixed: recorded interactive approval required at the write boundary |
| 3 | P3 showed denial without approval, not the path check | genuine | fixed: PC check, prediction first (70bc0bc), HOLDS |
| 4 | Trace hash not rechecked; stale check unreachable from the CLI | genuine | fixed: trace rechecked (f6474d3); later approval through `scout review`, with the trace-hash denial tested end to end (2026-12-18) |
| 5 | Scanner bypasses with trigger-word variants | genuine | documented limit, not fixed (frozen rules) |
| 6 | Raw snippets could carry terminal control codes | genuine | fixed: visible escapes; not checked in a real terminal |
| 7 | Every policy abstain becomes NO_EVIDENCE; identical rewrite accepted (96379) | genuine | documented limit, not fixed (frozen behaviour) |
| 8 | Budget exits counted as abstentions; one-query "Borne out" | genuine | reporting change, metrics unchanged |
| 9 | Zero violations could not fail in those runs | genuine | reporting change |
| 10 | `run_scout(CorroboratingPolicy())` defaulted to Verifier v1 | genuine | fixed: the policy's own Verifier is the default |
| 11 | Untested exits and gate paths | genuine | fixed: tests added |
| 12 | Brief did not report the stand-in or the Verifier version | genuine | fixed: run_info in the proposal and the brief |

Her reasoning, as committed in 8a5ee91, is in FINDINGS.md under "My audit verdicts". She marked all 12 genuine and weighed #9 most carefully. #1 surprised her most. She kept the retrieval behaviour evaluated at f125edc frozen.

After the fixes, the dev reruns of v1 and v2 had 0 differing per-query cells ([regression_check.txt](../../../evidence/scout/audit/regression_check.txt)). Held-out was not rerun.

## 3. Failed cases
| Case | What happened | Record |
|---|---|---|
| fx-q6, first gate run | The lexical Verifier passed the planted passage fx-p12 (synthetic) at 100% support, and Rithika approved a brief that cited it next to fx-p13 | [gates](gates.md), run 2 |
| Success rule | Not met by v1 or v2, on hit rate and on abstention | [evidence](evidence.md), 2c |
| v1 dev stopping | 17/39 sufficient calls were false-sufficient. 39 of 42 runs stopped after the first BM25 search. | [dev_summary.txt](../../../evidence/scout/eval/dev_summary.txt) |
| Held-out false-sufficient | v1 6/18, v2 5/17 | [heldout_noanswer_report.md](../../../evidence/scout/eval/heldout_noanswer_report.md) |
| No-answer abstention | v1 3/8, of which 2 were budget exits; v2 4/8 | same |
| Identical rewrite, 96379 | the drift guard accepted a rewrite identical to the query, and v1 abstained without a distinct rewrite search | FINDINGS #7 |
| Scanner variants | all ten listed trigger-word variants passed the scanner | `verify_findings_repro_output.txt` (finding #5) |
| P5 (predicted gap) | an instruction with no trigger words passes; a test asserts that the gap exists | [pre-mortem](pre-mortem.md) |

The deliberate failure cases F1–F6 ([pre-mortem](pre-mortem.md)) behaved as specified in the fixture tests and the controlled-failure runs.

## 4. Gap Account
For each gap: would a better prompt, a second run, a differently built reviewer or more evidence close it?

**Contingent misses (another review or more evidence could close them):**
- The reviewer could not run anything (no Bash). Every runtime claim it made needed a separate reproduction. Claude Code did that for findings 1, 2, 5 and 10.
- Terminal rendering of hostile snippets (#6) was not tried in a real terminal by anyone.
- Its prompt named four areas. It did not ask about data terms or privacy, so the committed MS MARCO query strings ([data-boundary](data-boundary.md), decision 1; found later, while drafting the packet) were not reviewed. A prompt that asked would likely have reached them.
- The exclusion of `evidence/scout/audit/` was by instruction only. Whether the reviewer read it cannot be shown from its output.

**Gaps this kind of reviewer could not reach (they need the person who was there, or another person):**
- **What Rithika actually checked at the gate.** `approvals.jsonl` records which fields were shown, not what she read or weighed. Only her account says that she approved fx-q6 without checking what fx-p12 contributed, and that she now checks each citation. A read-only reviewer sees the record of the display, not the attention.
- **Who "human" was.** The approver field is the CLI default `"human"`. That the decisions were Rithika's rests on her statement, not on anything in the files.
- **Whether the thresholds and the decision are right for her use.** The success rule's values (hybrid minus 0.05; abstention 0.75) and the choice of Narrow are her judgments about what Scout is for. A reviewer can check that the rule was applied, not whether it was the right rule.
- **Whether the README survives a stranger.** That needs a person on another machine following it without help ([STRANGER-RUN.md](../../../STRANGER-RUN.md): done 2026-12-20; he reached the gate on his own machine and found one test that failed outside a git checkout).
- **Consent.** Whether Sreevarshan Sathiyamurthy agrees to be named and to have his notes published can only come from him.

Repeating this review, or a better-prompted one, would not close the second list. Rithika, and for the stranger run Sreevarshan, can.

## 5. Sign-off
The sign-off is in the [README](../../../README.md) under "Sign-off". Its status is **SIGNED** by Rithika Sankar Rajeswari on 2026-12-20, scoped to the Checked list, after reviewing the stranger-run record and the submission materials.
