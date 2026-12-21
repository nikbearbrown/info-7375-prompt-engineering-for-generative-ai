# Audit note (packet document 9/10)

Arundhati K · INFO 7375 · Final Project · persona: fictional (see SOURCES.md)

> Skeleton written by Claude Code on 2026-12-13. The questions are quoted from the assignment brief (Chapter 15 packet
> list) and are **not** a proposed structure. Everything under **[ARUNDHATI]** is mine, in my own words. Later changes go
> under **Revisions** with a date.

**What the brief asks:** predictions before critique, a reviewer's findings (judged genuine or false positive by you), failed cases, and a Gap Account: what a reviewer of that kind could never reach.

**[ARUNDHATI]**

*My text, sent in chat 2026-12-19, pasted verbatim by Claude Code (format sample for an invented library agent). Corrections to §1, row 1, §3 and my verdicts on #7 and #8 (after inspecting the code and tests in my terminal) are my later wording; the two log filenames in row 1 were filled in by Claude Code.*

## 1. My prediction before the critique

Prediction 3 was recorded in `PREDICTIONS.md`, commit `f36683f6`, at 19:42 EST on 2026-12-19.

I expected the reviewer to find three weaknesses: the related-record safeguard could send too many employers to human review, the five-company holdout was too small to support broad reliability claims, and the agent only prints job URLs instead of applying automatically.

I expected the reviewer might miss that the sponsor dataset does not provide enough information to confirm whether similarly named companies are parent companies, subsidiaries, or unrelated businesses. I also thought it might overlook that `unknown` means the employer was not found in the dataset, not that the employer does not sponsor visas.

My confidence was 55%.

## 2. The reviewer's findings, judged by me

| # | Reviewer's finding | My judgment | Why |
|---|---|---|---|
| 1 | The approval log can be edited to create or extend an approval. | Genuine; fixed | The original gate trusted information from the approvals log. The original approval-gate weakness was addressed in commit `41f008c1`. The tests that exposed the issue before the change and the tests that passed afterward are recorded in the before-and-after test logs (`evidence/logs/07-approval-gate-tests-before-code.txt`: 11 errors before; `evidence/logs/08-approval-gate-tests-after-code.txt`: 104 OK after, on Python 3.15.2 and 3.9.6). |
| 2 | The permission policy table is not enforced throughout the real execution paths. | Genuine | I reproduced this by running the grep command myself. It showed that the policy requirement was not used throughout the real action paths. The tests for apply/email denial did not prove that those actions were blocked in actual execution. |
| 3 | No final-project proposal has reached approval; real runs only looked up Stripe, Figma, and Notion. | Genuine | The reviewer correctly distinguished between testing proposal generation and demonstrating a proposal reaching approval and action. |
| 4 | The reference sheet was filled in after the D outputs were visible. | Genuine | This was already disclosed in my evaluation notes. I had expected the reviewer might notice the ordering issue, and it did. |
| 5 | The evaluation checks only the result word, so a matcher sending everything to a person could score 5/5. | Genuine | Matching the expected result category does not prove that the matcher selected the correct legal entity or made a useful decision. |
| 6 | The related-record safeguard creates too much manual review, and holdout precision rests on a single result. | Partly genuine | The safeguard is conservative, and the five-company holdout is small. However, the 40% figure refers to dataset rows with another row sharing the same first word; it does not mean 40% of actual employer lookups go to a person. |
| 7 | Postings over the budget skip the sponsor recheck, and there is no test for this. | Genuine | I inspected `agent.py` around line 74 and the related test around line 142. The over-budget path appears to skip the sponsor recheck before the action. The test does not exercise the complete action path for an over-budget posting, so it does not prove that the recheck happens in this situation. I consider this a genuine gap and an unresolved limitation. |
| 8 | Two tests are weaker than their names suggest. | Partly genuine | I inspected `test_final.py` around lines 69 and 156. Both tests pass, but their coverage is narrower than their names suggest. They check specific conditions rather than fully proving that the real execution paths enforce the expected behavior. I would not treat these tests alone as proof of end-to-end enforcement. The reviewer is partly right that the test names overstate what they establish. |

**Prediction comparison:** Some of my predicted weaknesses were found, including the conservative review behavior and the small holdout. The reviewer also identified important issues I had not predicted, particularly the approval-log weakness and the permission-policy enforcement gap.

## 3. Failed cases and improvements

- The scored evaluation run (commit `31db7cab`) exposed the D1 and D2 problems. The matcher returned `record found` where my expected outcome was `needs a person`. The recovery change introduced the related-record review rule, and the later recovery run (`99085d7d`) passed D1–D5 without changing the holdout results.
- The approval-gate review exposed a separate weakness in trusting the approvals log. I addressed it in commit `41f008c1`; the before-and-after test logs are cited in row 1 above.
- The five-company holdout returned one correct automatic match, one human-review result, and three unknown results, with no wrong automatic matches. This is a small evaluation, not proof of general accuracy.

## 4. Gap account: what the reviewer could not establish

The reviewer worked from a clean copy and reproduced the committed results, which gives me confidence in the reproducibility of the code and tests. However, there are things an offline file-reading reviewer cannot establish by itself:

- Whether my SEC EDGAR reference labels correctly identify the intended legal entities. That requires checking the original public records.
- Whether the sponsor dataset accurately represents an employer's current sponsorship position. An `unknown` result only means no matching record was found in the dataset.
- Whether the dataset's similarly named companies are actually parent companies, subsidiaries, or unrelated businesses. The dataset does not provide enough relationship information to confirm this.
- Whether another person can successfully follow the instructions and run the project independently on their own machine. That requires an actual stranger run.
  Update — December 20, 2026: The stranger run has now been completed by a classmate. The results and verification are documented in STRANGER-RUN.md (commit 322bf852). *(my text, pasted verbatim by Claude Code)*
- Whether the conservative human-review rule saves enough time to justify the additional manual work. That depends on how a person uses the system.

The review helped me distinguish between tests passing and the system being safe and useful in real situations. I also learned that a test name or a permission table is not enough evidence unless the actual execution path enforces the behavior.


## Revisions
