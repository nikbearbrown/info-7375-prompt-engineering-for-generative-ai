# Contributions — WorthLoop

**Author:** Prasad Shinde
**Date:** 2026-12-19

## 1. Project ownership

WorthLoop is my individual final project, developed
with AI assistance and built on my earlier Job-Search
Agent assignments.

I retained responsibility for the project's scope,
requirements, permissions, evaluation, approval
decisions and final release decision.

## 2. Contributions and their evidence

| Contribution | My responsibility | Evidence |
|---|---|---|
| Problem and scope | Defined the transition from GistGap to WorthLoop | README.md, FINAL_CONTRACT.md |
| Contract and controls | Defined permitted actions, boundaries and approval requirements | FINAL-CP3, FINAL-CP4 |
| Predictions | Established expected outcomes before the relevant runs | PREDICTIONS.md |
| Held-out evaluation | Assigned blind labels and interpreted the evaluation results | FINAL-CP6, SEAL.md |
| Implementation oversight | Reviewed build plans and resolved decisions before implementation | DECISIONS.md, review/ |
| Human approval | Reviewed packet claims and recorded approval, refusal and deferral decisions | approvals.tsv |
| Controlled failure | Predicted, triggered, caught and authorized recovery from the misleading claim | FINAL-CP48 to FINAL-CP55 |
| Verification | Executed verification commands and reviewed their results | VERIFICATION.md |
| Stranger run | Organized the independent run, obtained consent and evaluated the observations | FINAL-CP67 to FINAL-CP70 |
| Audit and reflection | Considered review findings and retained the NARROW decision | FINAL-CP71 to FINAL-CP73 |

## 3. AI contributions

Claude.ai assisted with planning, critique,
evaluation judgments and documentation.

Claude Code implemented the seven recorded builds,
including the evaluation tools, MCP approval
boundary, packet commands, local handoff and
offline verifier.

Documentation and review assistance are described
in [SOURCES.md](SOURCES.md). The build prompts
and reports are preserved in [review/](review/).

I do not claim that every line of implementation
or documentation was independently written by me.

## 4. Independent human contribution

Manan Gandhi participated as the independent
stranger-run reviewer on 2026-12-18.

He ran the standalone project, answered the blind
claim-review questions and provided the escalation
judgment. He consented to being named in the project.

He did not contribute to the implementation.

His contribution is documented in
[STRANGER-RUN.md](STRANGER-RUN.md) and
[peer_answers_2026-12-18.txt](review/peer_answers_2026-12-18.txt).

## 5. Commit history

At FINAL-CP73 (059f7f00), the final-project folder
had 84 commits.

| Category | Count |
|---|---:|
| Git commits authored under Prasad Shinde | 84 |
| Commits with a Claude co-author trailer | 7 |
| Commits without a Claude co-author trailer | 77 |

These counts describe Git metadata. The absence
of a co-author trailer does not establish that
a commit received no AI assistance.

The history can be inspected using:

    git log --oneline -- .
    git rev-list --count 059f7f00 -- .
    git log 059f7f00 --format='%h %s%n%b' -- .

## 6. Accountability

My contribution is not measured solely by the
amount of code I typed. It includes the decisions,
requirements, expected outcomes, verification
and interpretation that govern the implementation.

I remain accountable for understanding the
submitted system, explaining its behavior and
recognizing its limitations.

My release decision is NARROW, as documented in
[transfer-reflection.md](packet/transfer-reflection.md)
and [SIGN-OFF.md](SIGN-OFF.md).