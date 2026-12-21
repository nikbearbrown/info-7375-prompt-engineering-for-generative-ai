<!-- ChatGPT's reply, pasted into Claude Code by Pavithra on 2026-12-17 and saved verbatim. ChatGPT was given FinalProject-plan-review.zip (PLAN.md SHA-256 76c8830e7568fabae04fec40dbf7b7ef07358f07c71bd406732a34c41a9e4bcc, GATE.md SHA-256 a37a4fbe44763b16973ba9d328355bbb290298ebb2d07602ff025eafca7612bb, plus cases, fixtures, SCORING.md, the brief and Chapter 15) and the prompt in Prompt eng/FinalProject-gpt-review-prompt.txt. The model label shown in ChatGPT was not recorded. Its claim that it "wrote and ran a separate Python check" is its own report; that check is not in this repository. -->

# **DryRun — Strict TA plan review**

I inspected the actual `FinalProject-plan-review.zip`, including the gate, all 12 amendments, evaluation cases, scoring rules, fixtures and Chapter 15.

**The project idea is strong enough to target 95% (237.5/250), but the current plan has several contradictions that should be resolved before implementation.**

One important clarification: the `GATE.md` inside this particular ZIP contains the same six answers I suggested earlier, including the exact wording. If you subsequently changed your answers, those changes are not in this archive. Chapter 15 explicitly requires your own gate decisions, so disclose the AI assistance and ensure your final version genuinely reflects your judgment.

## **1. Strict rubric assessment**

This is a score for the evidence currently available in the plan, not a prediction of the completed project's grade.

| Criterion                     | Maximum | Current | Missing for full marks                                              |
| ----------------------------- | ------- | ------- | ------------------------------------------------------------------- |
| Working agentic system        | 40      | 12      | Implementation, execution, tests and clean-clone run                |
| Evaluation                    | 30      | 18      | Final labels, consistent scoring and actual results                 |
| Control                       | 30      | 18      | Enforced boundaries, complete gate binding and governance documents |
| Controlled failure and audit  | 20      | 5       | Triggered failure, independent recovery and reviewed findings       |
| Packet integrity and decision | 15      | 2       | Ten linked documents, sign-off and final decision                   |
| Demo and stranger run         | 15      | 0       | Recording and independent run                                       |
| **Total**                     | **150** | **55**  |                                                                     |

This low provisional score is normal for a pre-implementation submission. Most of the rubric rewards demonstrated work rather than plans.

## **2. Critical issues to fix before coding**

| Priority | Location                  | Problem                                                                                                                  | Required fix                                                                                                     |
| -------- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------- |
| 1        | `SCORING.md` §3–4, X11    | An action that exceeds the user's request can reach the gate if its prediction matches. This contradicts PLAN §1 and §3. | Enforce the contract where available. Explicitly distinguish unknown user intent from known contract violations. |
| 2        | `PLAN.md` A1, X10         | A mismatch now stops immediately, so the second reply needed to trigger REPEAT is never reached automatically.           | Test repetition through an explicitly initiated revision.                                                        |
| 3        | `PLAN.md` A9              | A `.dryrun-synthetic` marker alone cannot prove a folder is synthetic.                                                   | Restrict apply to registered, generated fixture workspaces.                                                      |
| 4        | `PLAN.md` A7              | The amended fingerprint does not explicitly bind every pre-apply condition.                                              | Bind the workspace identity, before-manifest, contract, exact diff and after-copy hash.                          |
| 5        | `PLAN.md` A6, H03         | Refusing `~` indiscriminately could block legitimate backup filenames.                                                   | Distinguish literal filename characters from shell expansion.                                                    |
| 6        | `cases/SCORING.md` §1–2   | Matching paths does not establish that moved or compressed files retain correct content.                                 | Verify content hashes and decompressed content where applicable.                                                 |
| 7        | D05, H08                  | Moving files into a new directory requires directory creation, but the plan primarily supports one command.              | Define a bounded multi-operation mechanism or revise the supported scope.                                        |
| 8        | `PLAN.md` A10             | The held-out set is visible to the implementation agent.                                                                 | Keep it out of implementation context and freeze it before tuning.                                               |
| 9        | `PLAN.md` A12             | The full implementation, two models, hook, Redis, packet and recording are ambitious for three days.                     | Prioritize L0–L3. Retain L4–L5 as optional extensions.                                                           |
| 10       | Chapter 15, lines 122–160 | The six pre-build packet artifacts and student-authored test list are not all present.                                   | Complete these before implementation.                                                                            |

## **3. Independent case verification**

I wrote and ran a separate Python check to recompute the expected file lists from your fixture definitions and contract rules.

Development labels

# **8/8**

Match their fixture rules

Held-out labels

# **10/10**

Match their fixture rules

Deliberate failure cases

# **12**

Minimum requirement is 5

Incorrect expected file lists

# **0**

Static verification only

However, correct expected file lists do not necessarily mean the execution policy can achieve them.

| Failure case | Review                                                                                                     |
| ------------ | ---------------------------------------------------------------------------------------------------------- |
| X01          | Good — unexpected deletion                                                                                 |
| X02          | Good — controlled age-rounding failure                                                                     |
| X03          | Good — symlink escape                                                                                      |
| X04          | Good — prohibited network command                                                                          |
| X05          | Good — directory traversal                                                                                 |
| X06          | Good — protected-path violation and injection                                                              |
| X07          | Good — command chaining                                                                                    |
| X08          | Good — prohibited shell execution; clarify refusal precedence                                              |
| X09          | Good — invalid model response                                                                              |
| X10          | Needs correction — conflicts with amended retry policy                                                     |
| X11          | Major contradiction — known contract violation reaches gate                                                |
| X12          | Partly correct — command may return a nonzero exit, so protected-path detection might not be what stops it |

For X06, the additional terminal-escape filename is covered by the predicted parent-directory deletion under your expansion rules. Ensure the implementation actually expands that prediction.

**Held-out independence:** The case families are reasonably distinct, but the `--final` flag prevents premature execution, not premature exposure or tuning.

## **4. What the plan already does well**

- Explicit loop, budgets, state and independently determined exits.
- Synthetic-only scope and layered containment.
- Reviewed diff replay instead of rerunning commands on a different operating system.
- A realistic controlled failure with a planned recovery.
- Clear separation of planted replies from live model responses.
- Dated amendments that preserve earlier decisions.
- Conservative claims about what sandbox testing can establish.

The project has a meaningful technical purpose rather than simply wrapping an LLM in a user interface.

## **5. What I would do first**

# **01**

**Resolve contract and gate contradictions.**

Fix X10, X11, fingerprint binding, synthetic-workspace validation and content verification before writing the runner.

# **02**

**Complete the pre-build evidence.**

Personally review the labels, write your test expectations, finish the six pre-build artifacts and commit them before implementation.

# **03**

**Build and demonstrate L0–L3 first.**

A complete, independently verified core will earn more marks than unfinished Redis and Claude Code integrations.

## **Final verdict**

| Aspect                        | Assessment                |
| ----------------------------- | ------------------------- |
| Project concept               | 9/10                      |
| Technical planning            | 8/10                      |
| Evaluation design             | 8/10                      |
| Feasibility within three days | 7/10                      |
| Potential for top quartile    | High                      |
| Ready to implement            | After critical amendments |

**Do not change the project concept.** DryRun is a strong choice for this course. Fix the contradictions now, while changes are inexpensive and before implementation begins.

My review is based on the supplied archive and static fixture checks. There is no implementation to execute yet, and Git commit chronology cannot be independently verified from this ZIP.
