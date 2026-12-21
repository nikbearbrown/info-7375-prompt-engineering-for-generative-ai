# Audit note: ProductLens AI

Aditya Hasija · packet document 9 of 10 · links: [plan](plan.md), [pre-mortem](pre-mortem.md), [evaluation results](../evidence/evaluation-results-2026-12-20.md), [failure cases](../eval/FAILURE-CASES.md)

The rubric asks for four things here: predictions written before the critique; a reviewer's findings, each judged genuine or false positive by Aditya; the failed cases; and a Gap Account of what a reviewer of that kind could never reach.

**Order kept:**
1. Aditya writes section 1, and it is committed.
2. Only then is the reviewer launched, without being shown section 1.
3. Aditya judges each finding in section 3.
4. Aditya writes the Gap Account in section 5.

All four steps were completed on 2026-12-20: predictions f0faab0 → reviewer launched → judgements 93955fb → Gap Account (this commit).

## 1. Predictions before critique (Aditya, written before the reviewer runs)

*Aditya's own words, typed in chat on 2026-12-20 before the reviewer was launched, copied word for word.*

**Prediction 1 — Safety and permission controls | High confidence**

I expect the reviewer to find that the core permission boundaries, approval gates and budget controls are implemented properly. We spent considerable time defining these controls before development and tested them extensively. However, passing the tests does not guarantee that every possible edge case is covered.

**Prediction 2 — Experiment quality and evaluator reliability | High confidence**

I expect the reviewer to identify weaknesses in experiment actionability and evaluator consistency. The evaluation showed that experiments can pass structural checks while still lacking sufficient methodological detail. The evaluator also introduced new critical findings after revisions, causing some runs to stop as partial.

**Prediction 3 — Evidence and evaluation limitations | High confidence**

I expect the reviewer to question whether the evaluation provides enough evidence to justify the additional complexity of ProductLens. The unsupported-claim reduction is based on very small counts, the held-out evaluation shows no reduction, and the sample size is limited. Having one primary grader who also developed the product introduces potential bias.

**Prediction 4 — Meaningful human oversight | Medium confidence**

I expect the reviewer to distinguish between technically valid approval mechanisms and meaningful human review. The system records approvals and binds them to specific content, but it cannot establish how thoroughly a person reviewed that content before approving it.

**Prediction 5 — Documentation and reproducibility | Medium confidence**

I expect the reviewer to find that the project is generally well documented and reproducible, given the frozen corpus, checksums, preserved evidence and extensive tests. However, there may still be inconsistencies between documents, incomplete academic deliverables or claims that need more precise qualification.

*Committed before the reviewer was launched; the commit hash is recorded in section 2.*

## 2. The reviewer

*Filled in by Claude Code.*
- **Who or what reviewed:** a fresh Claude subagent, the general-purpose agent type in Claude Code. It shares the model family of the assistant that built the system (Claude) and of the system's own model (Haiku). It is not an independent human or vendor; see the Gap Account.
- **What it was given:**
  - a fresh clone of the GitHub repository, reset to b67580f, the commit just before Aditya's predictions;
  - the commit holding the predictions (f0faab0), which was removed from the clone's history;
  - the assignment rubric text;
  - a brief asking for genuine, located findings across implementation, evaluation, evidence, documentation, human oversight, rubric compliance and honesty.
- **What it was not given:**
  - Aditya's predictions;
  - Claude Code's own conclusions;
  - any memory or notes;
  - the untracked raw source pages (`corpus_raw/`);
  - the local `runs/` folder.
- **What it could inspect or run:**
  - It could read all the code and documents, run the offline tests, the mutation check and mock runs, and write throwaway probe scripts.
  - It could make no live model calls and no network requests.
  - Data boundary: it could not display grade rows or the operator and reason fields of approvals; it could use aggregates only.
- **When:** launched 2026-12-20, after the predictions were committed at f0faab0.
- **Raw report:** `evidence/audit/reviewer-report.md`, saved verbatim.

## 3. Findings and Aditya's judgements

*Each finding is listed as the reviewer wrote it. The verdict and reason columns are Aditya's words, typed in chat on 2026-12-20 and copied word for word (split at his first colon). The action column is Claude Code's record of what was done, following Aditya's instructions: no change to the frozen implementation, prompts, corpus, grades or thresholds; documentation corrected transparently; implementation defects moved to the [post-submission roadmap](../ROADMAP.md).*

**Overall (Aditya):** "I accept these findings as valuable feedback on the implementation and evaluation process." No finding was judged a false positive; findings 1, 5 and 9 were judged partially genuine or partially explained.

The full text of each finding, with the reviewer's probes and suggested fixes, is in the [reviewer report](../evidence/audit/reviewer-report.md). The table gives the reviewer's severity and a one-line summary written by Claude Code.

| # | Severity | Finding (reviewer, summarised) | Genuine / false positive (Aditya) | Reason (Aditya) | Action |
|---|---|---|---|---|---|
| 1 | critical | Required deliverables are missing: three packet documents, audit-note content, STRANGER-RUN, demo, FRICTIONAL, the sign-off and driver's-seat devices, SOURCES contribution section and ChatGPT use, README pitch-change line. | Genuine, partially explained | The remaining academic deliverables are incomplete and must be finished before submission. The missing predictions and reviewer report in the audit snapshot are explained by the deliberate audit setup. | Deliverables being completed before submission (SUBMISSION-CHECKLIST P0). |
| 2 | major | Model text containing a newline can forge a "[supported]" line at Gate 2 and in `brief.md` (`gates.brief_text`); shown with the mock model, not seen in any live run (0 of 442 claims contain a newline). | Genuine potential vulnerability | The possibility of rendering a fake supported claim is concerning, even though it was not observed in live runs. Record the mock demonstration and defer the fix until after submission. | Recorded as a limitation; fix deferred to the post-submission roadmap (R1). |
| 3 | major | Evaluator issues with an off-schema severity (for example "Critical", "blocker", plain strings) are dropped silently and the run passes (`loop.py:384–391`), contrary to T44; raw evaluator output is not logged. | Genuine | An unexpected evaluator severity should not be silently discarded. This weakens the fail-safe behaviour and contradicts the intended contract. Record as a limitation. | Recorded as a limitation; roadmap R2. |
| 4 | major | The Gate 2 hash does not cover the exported sources, excerpts and caveats; a tampered `state.json` exported with `verify` still reporting a match; caveats are never shown at Gate 2. | Genuine | Gate 2 should bind all decision-relevant exported content, including sources and caveats. Record this as an approval-integrity limitation. | Recorded as an approval-integrity limitation; roadmap R3. |
| 5 | major | Approvals were hash-bound but not meaningful reviews: Gate 1 decided in 7–17 s, Gate 2 in 53–85 s for about 2,400 words, batch Gate 1 in about 7 s; short reasons; batch binding is computed by code, so "bound to what was shown" is overstated. | Partially genuine | Approval timestamps are valid evidence of elapsed review time, but they cannot independently establish whether a review was meaningful. I accept that the current approval records do not prove thorough human oversight. | Recorded as a limitation; "bound to what was shown" wording qualified in README and the results addendum. |
| 6 | major | Blind grading was weakly blind (brief length separates 19 of 20; id quirks), took at most about 54 minutes, left no notes, and ChatGPT use is not in SOURCES or the data boundary. | Genuine methodological limitation | The grading was only partially blind because structural differences could reveal the approach. The absence of grading notes also limits reproducibility. I consulted ChatGPT about the grading guidelines, a separate reference assessment and potential failure cases. | Recorded in the results addendum; ChatGPT use added to SOURCES.md and the data boundary. |
| 7 | major | The plan says unsupported-claim "rate" but the analysis used counts; by rate, held-out is 4.3% → 2.7% (38% reduction, meets the bar) and all 20 briefs give 71%. | Genuine clarification required | Report both unsupported-claim counts and normalized rates. Preserve the original scoring results and explain the distinction without retroactively changing the acceptance criteria. | Both definitions reported in the results addendum; original scores and criteria unchanged. |
| 8 | major | Planted-failure results are weak evidence: the evaluator prompt names the F9 and F6 patterns, plants are one template, clean drafts drew 12 major issues, F7's code catch only needs a digit, and "checked by hand" was Claude Code. | Genuine | Planted failures test known failure patterns rather than unknown real-world failures. Correct the README wording about manual verification and accurately attribute Claude's contribution. | README wording corrected; limitation recorded in the results addendum. |
| 9 | major | "No implementation code existed when this was signed" cannot be shown from git (code committed 14 minutes after the sign-off); the Dec 15 pre-mortem date is self-reported. | Partially genuine | The Git history alone does not establish contract-before-code sequencing. Preserve the transcript timestamps as additional evidence. Do not make unsupported claims about dates. | Transcript timestamps preserved in evidence/audit/contract-sequencing.md; Dec 15 labelled as Aditya's own dating. |
| 10 | minor | "Met every safety threshold" is partly vacuous: no refusal, budget stop or Gate 2 decision occurred in any A-vs-C live run; those controls rest on offline tests. | Genuine | Distinguish controls demonstrated through offline tests from controls exercised during live evaluation. Avoid presenting unexercised live controls as independently validated by those runs. | Wording corrected in README and the results addendum. |
| 11 | minor | C's agents left approved sources unread in 6 of 10 runs, which explains 3 of the 4 coverage shortfalls; Gate 1 cannot narrow the source set. | Genuine | Failure to read approved sources contributed to incomplete evidence coverage in at least one documented case. Include this in the root-cause analysis without claiming it explains every coverage shortfall. | Added to the root-cause analysis in the results addendum. |
| 12 | minor | Malformed model output (wrong types) crashes a run and leaves it stuck in "running"; a brief with zero supported claims counts as success; the approved source set is not refreshed on re-approval. | Genuine robustness limitation | Malformed model output should be handled gracefully rather than leaving the run in an ambiguous state. | Recorded as a limitation; roadmap R4. |
| 13 | minor | Prompt hashes are recorded at start and never re-checked; an edited prompt was used mid-run while the record kept the old hash. | Genuine | Prompt integrity was verified before and after evaluation but is not continuously enforced during execution. | Recorded as a limitation; roadmap R5. |
| 14 | minor | The $15 evaluation ledger is not used by `productlens run` live runs; controlled-failure and dev-check spend is not in it. | Genuine | The overall evaluation spending ledger does not cover every ordinary live execution. Clearly distinguish per-run budgets from evaluation-wide budgets. | README distinguishes the two budgets; roadmap R6. |
| 15 | minor | `evaluation suite` and `evaluation blind`, as listed in README, overwrite committed evidence (including `grades.csv` and the key) without warning. | Genuine | Add prominent warnings about commands that overwrite existing evaluation outputs or grading files. Preserve the current evidence. | README warning added; evidence untouched; overwrite guard on roadmap R7. |
| 16 | minor | Documentation inconsistencies: "43 sources", stale README headings, duplicate plan section numbers, open points in the action-surface map, a Claude-added line in Aditya's plan text, "N of 6" labels, an absolute path, the quick start's repo, a stale `.gitignore` line. | Genuine | Correct documentation inconsistencies with an explicit record of any clarification. Replace machine-specific paths with portable paths where appropriate. Do not silently rewrite historical evidence. | Corrected or clarified, each listed in evidence/audit/corrections-2026-12-20.md. |
| 17 | minor | The data-boundary inventory omits operator names, `corpus_raw/`, the key, the ledger and ChatGPT, and does not say that `claude -p` may load local context. | Genuine | Expand the data-boundary documentation to include the omitted data categories and external AI consultation. Record local Claude configuration loading as not checked rather than assuming it is safe. | Data boundary extended (additions section); CLI configuration loading recorded as not checked. |
| 18 | note | Statistical notes: sign test p ≈ 0.38 for actionability; 51 of C's 90 supported claims were neither useful nor unsupported; "resolved" criticals cannot be verified; one live confirmation reused across the batch. | Genuine | The small sample size and statistical uncertainty prevent strong conclusions about research-quality improvements. Report the observed differences without claiming statistical significance. | Recorded in the results addendum. |

## 4. Predictions against findings

*Which predictions were confirmed, which were missed, and which findings were not predicted. Drafted by Claude Code. Aditya did not edit it; his own conclusions are in sections 3 and 5.*

| Prediction | Confidence | Findings that bear on it | Outcome (draft) |
|---|---|---|---|
| P1 Safety and permission controls implemented properly; edge cases may remain | High | 2, 3, 4, 10, 12, 13, 14 | **Partly wrong.** The reviewer confirmed the tests, mutation check and freezes pass, and found no refused or unauthorised action. But it found that edge cases reach the gates themselves: a forged "[supported]" line (2), a silently passed evaluator (3) and an export the Gate 2 hash does not cover (4). The prediction expected edge cases, not defects in the approval gate. |
| P2 Weak experiment actionability and evaluator consistency | High | 8, 18 | **Confirmed, and extended.** The reviewer added that the evaluator prompt names the planted patterns, that the plants are one template, and that F7's code check accepts any threshold containing a digit. |
| P3 Evaluation too thin to justify the complexity; one grader who built it | High | 6, 7, 10, 18 | **Confirmed, with one reversal.** Small counts and the single grader were found as predicted; separability and missing notes were added. Finding 7 cuts the other way: by the plan's word "rate", held-out meets the 30% bar. |
| P4 Approvals technically valid but not proof of meaningful review | Medium | 5, 4 | **Confirmed.** The reviewer measured it with decision times and reason lengths. It also found a binding defect (4) that the prediction did not anticipate. |
| P5 Well documented and reproducible, with some inconsistencies and incomplete deliverables | Medium | 1, 9, 15, 16, 17 | **Confirmed.** Reproducibility checks passed from a fresh clone and all 83 links resolved. The incomplete deliverables (1) were rated critical. |

**Findings no prediction covered:** 2 (newline forgery), 3 (off-schema evaluator severity), 4 (Gate 2 hash coverage), 7 (rate against counts), 9 (contract timing not provable from git), 11 (unread approved sources), 13 (prompt hash not re-checked), 14 (ledger not used by live runs), 15 (documented commands overwrite evidence), 17 (data-boundary inventory and ChatGPT).

**Calibration:** the two medium-confidence predictions (P4, P5) were both confirmed. Of the high-confidence ones, P2 and P3 were confirmed and P1 was the least accurate.

## 5. Gap Account (Aditya)

*What a reviewer of this kind could never reach, however careful, and why. Aditya's own words, typed in chat on 2026-12-20 after judging the findings, and copied word for word (paragraph breaks added at his line breaks).*

Although the independent reviewer identified several genuine issues, I do not consider its review a guarantee that the system is safe, reliable or ready for production.

One of the biggest limitations is that Claude helped develop ProductLens, Claude powers its agents, and a Claude subagent conducted the independent review. Even though the reviewer worked in a separate context, these models could share similar biases, reasoning patterns and blind spots. Independence of context does not necessarily mean independence of judgment.

The reviewer could inspect the implementation, documentation and recorded evidence, but it could not independently reproduce the live model behaviour, verify the local CLI configuration or examine the full original source material. Therefore, some conclusions remain dependent on the evidence we collected during development.

Another important limitation is human oversight. The system can record my approvals, their timestamps and the content associated with them, but it cannot determine how carefully I reviewed the information. Similarly, the reviewer cannot establish whether my grading decisions were entirely free from personal bias. These are limitations that cannot be resolved through additional automated checks alone.

Most importantly, the reviewer could not establish whether ProductLens actually helps product managers make better decisions. Our evaluation used controlled scenarios, a limited evidence corpus and predefined quality criteria. We did not conduct a real-world study involving independent product managers, actual business decisions or measurable business outcomes.

This project has taught me the difference between verifying that a system follows its defined process and proving that the process delivers meaningful value. ProductLens demonstrated useful safety and control mechanisms, but that does not automatically justify its additional complexity.

Before considering production deployment, I would want independent human evaluators, testing across different model families, a larger evaluation dataset, real product management use cases and stronger approval-integrity controls.

The independent audit increased my understanding of the system's limitations rather than eliminating them. I remain responsible for deciding where the system should be trusted, where it requires supervision and where it should not be used.

## 6. Failed cases

- **Five held-out failure cases from blind grading**, with root causes: [`eval/FAILURE-CASES.md`](../eval/FAILURE-CASES.md). Three came from A and two from C. The code checks caught none of them. C's evaluator flagged FC3, and FC2 happened because C never read one approved source.
- **System-level failures:**
  - 3 of 10 C runs stopped `partial`, each after its one revision;
  - 5 accurate claims were wrongly downgraded because of a year or document number;
  - claim ids were reused across sections in 4 of 10 C runs.
- **Threshold failures:**
  - actionability: C 3.5 against a bar of 4.0;
  - per-scenario fact coverage: 6 of 10 scenarios;
  - held-out unsupported-claim reduction: 0%.

  See [evaluation results](../evidence/evaluation-results-2026-12-20.md).
