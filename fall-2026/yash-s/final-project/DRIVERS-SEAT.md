# The driver's seat — Final project

*Drafted by Claude Code on 2026-12-19 from the records ([SOURCES.md](SOURCES.md), the git history and the packet), and updated the same day after the stranger-run preflight. It replaces the short section that was in [SIGNOFF.md](SIGNOFF.md). **"Why this part stays mine" is mine to write.** I correct anything below that is wrong.*

## What Claude Code did

| Part | What | Where it shows |
|---|---|---|
| The code | Every Python file in this folder: the gate, the card, the agent loop, the review pages and server, the evaluation and labeling tools, D1–D5, the rewording tool, the reuse check, the independent check, the planted wrong versions, the review runner, `verification/record.py`, `verification/check_links.py` and the preflight and demo-rehearsal scripts. It copied or adapted the files reused from JS2–JS5 | [REUSE-MAP.md](REUSE-MAP.md); `6255d355` and later commits |
| The tests | 205 of the 218 tests, the test harness and the network guard, and the 109 planted wrong versions | [SOURCES.md](SOURCES.md); [wrong_versions.py](wrong_versions.py) |
| The drafts | README.md (drafts and proposals, which I apply myself), the ten packet documents, SIGNOFF.md, this file, STRANGER-RUN.md (instructions and template, no results), DEMO-SCRIPT.md, CONTRACT-ISSUES.md, EVALUATION-DESIGN.md, REUSE-MAP.md, SOURCES.md, and the prompts in FRICTIONAL.md. It also wrote the 10 development rewording sentences (author `claude`) | Each document's header |
| Interpretations | It raised 16 questions about the contract while building and proposed a reading for each ([CONTRACT-ISSUES.md](CONTRACT-ISSUES.md)). Where the code follows its reading, I confirmed it (for example, issue 16, on 2026-12-18) | CONTRACT-ISSUES.md; my amendments AM1–AM16 in [CONTRACT.md §15](CONTRACT.md) |
| Running things | The tests, the checks, the wrong versions, the development evaluations before and after the tuning, the one-time held-out evaluations (each once, after I unsealed them), the controlled failure (at my instruction), the independent review (once, with my authorization, 2026-12-19), the saved re-runs, the stranger-run preflight, the demo rehearsal, and the checks of the pushed commit from GitHub | [packet/evidence.md](packet/evidence.md), §6, §7 and §8 for the saved runs |
| Fixes | The corrections after the audit that follow my verdicts on the 11 findings (`3cd00945`), and the fix to `check_reuse.py` that its preflight found (2026-12-19) | [packet/audit-note.md](packet/audit-note.md); [evidence.md §7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs) |
| What it did not do | Write any evaluation label, any expected value, my predictions, my contract decisions or any held-out rewording variant. Run any git command that changes the repository. Make a real (LIVE) decision at the gate. Write my verdicts, my D5 judgment, my decision or my reflections | [SOURCES.md](SOURCES.md), "What Claude did not write" |

## What I did

| Part | What | Record |
|---|---|---|
| The scope and the contract | The project's scope and limits; the contract, approved and signed before any gate code; my amendments AM1–AM16; my decision on each of the 16 questions | `7c1e2cd2` (2026-12-16) before `6255d355` (2026-12-17); [CONTRACT.md §15](CONTRACT.md); [CONTRACT-ISSUES.md](CONTRACT-ISSUES.md) |
| My tests | The 40 expected values of G01–G10; the scenarios and expected outcomes of Y01–Y03 | `7c1e2cd2`; [g-expectations.csv](tests/my-cases/g-expectations.csv); [test_my_gate.py](tests/test_my_gate.py) |
| My predictions | My predictions in FRICTIONAL.md, including the controlled-failure prediction 5a; my audit predictions P1–P4 before the review | `7c1e2cd2`; `2ca10c63` |
| The evaluation | The split sizes and the seed; my pre-draw commitment; running the draw, the labeling and the seal; my review and finalization of all 40 labels (their initial preparation involved AI suggestions) | `2fcd3d3d`, `fa26a07c`, `bb84b5d1`, `20cccf28` |
| The rewording tests | The expected outcomes of RD01–RD10; my 10 held-out variants, written and sealed by me | `23729089`, `1f582733` |
| The order | Committing the development key map, then the tuning, then the unsealing, so the tuning could not see the held-out labels | `7f35e895`, `04610dd0`, `113243cf` |
| Judgments | My D5 judgment (not fully met); my recovery decision in the controlled failure (`needs_advice`); my verdict on each of the 11 review findings and the Gap Account | `a38cb4d5`; [decisions/prop-cf-1/1.json](simulated/decisions/prop-cf-1/1.json); `fb2105a2` |
| Git | Every commit in this folder, and the push | `git log -- .`, run in this folder |
| My clean-clone test | The tests and the reuse check from a fresh GitHub clone of the pushed commit (2026-12-19); not a stranger run | [STRANGER-RUN.md](STRANGER-RUN.md) |
| Still mine, not done yet | The sign-off and my decision (ship, narrow, defer or stop); a stranger run, if someone runs it; the demo recording and its narration | [SIGNOFF.md](SIGNOFF.md), [STRANGER-RUN.md](STRANGER-RUN.md), [DEMO-SCRIPT.md](DEMO-SCRIPT.md) |

## What the project's own rules make mine

These come from documents, not from this file:

- **The approver.** "The only approver is Yash Saraf" ([CONTRACT.md C1.1](CONTRACT.md)). Every gate decision, its reason, the pause and the resume need a name on the approver list.
- **The gate device.** The brief defines it as "the contract and tests you wrote before Claude implemented" ([the assignment brief](../../../assignments/assignment-final-project.md)). The git order shows it: `7c1e2cd2` before `6255d355`.
- **The labels.** The evaluation design says "I label the development cases blind" and "I label the held-out cases blind, and seal the labels", and that no held-out label is opened by Claude Code ([EVALUATION-DESIGN.md §3.3](evaluation/EVALUATION-DESIGN.md)).
- **The sign-off.** It states "whether you signed or withheld" ([the brief](../../../assignments/assignment-final-project.md)); only I can do that.

## The limits of AI assistance in this project

- **Claude Code's tests check Claude Code's code.** 205 of the 218 tests and every planted wrong version are its own. A misunderstanding of the contract could appear in the code and in its tests alike. My G01–G10 values and Y01–Y03 are the only tests whose expectations came from me before the code existed.
- **Its tests missed some of its own mistakes until something outside them ran:** the browser-form defect (found in a real browser, 2026-12-18), the add-time check that no test could see (GAP15, closed after the audit), and the README and `check_reuse.py` problems found by the preflight.
- **The independent review was also a Claude model.** It worked on a copy, with read-only tools and without my predictions, but it is not a human audit, and my verdicts decide what its findings mean ([audit-note.md](packet/audit-note.md)).
- **It cannot be the stranger.** Its preflight follows the README the way its author reads it, on my machine.
- **It has no standing to decide.** Whether a posting suits Priya, whether a result is good enough and whether to ship are judgments about consequences; it can lay out the evidence, not own the outcome.

## Where the line was not clean

- **The controlled-failure approval was submitted by Claude Code under my approver name**, at my instruction, through a headless browser. Its reason said so, but the gate cannot tell who sent a decision (audit F5; [SIGNOFF.md](SIGNOFF.md), Not checked 4). The gate refused it (`card_changed`). The recovery decision after it, `needs_advice`, is mine.
- **The demo rehearsal also submitted an approval under my approver name**, in a scratch copy that was then deleted, with a reason saying it was a rehearsal. No record of it is in this folder except the saved output.
- **The labels:** their initial preparation involved AI suggestions (ChatGPT); I reviewed and finalized all 40. The evaluation measures agreement with my finalized labels, not with labels independent of AI assistance.
- **My tests run inside Claude's code.** G01–G10 read my expected values, but Claude Code wrote the scenarios and the support code. Y01–Y03's scenarios and outcomes are mine; Claude Code wrote their implementation at my request.
- **I review Claude's code; I did not write it.**

My plan for this split, before the work began, is my answer to 8a in [FRICTIONAL.md](FRICTIONAL.md).

## Why this part stays mine

I believe the final responsibility for this project should stay with me because an AI agent can help automate tasks, but it cannot take responsibility for the consequences of its decisions. Claude Code implemented most of the system and helped me test it, but I was responsible for defining the rules, reviewing the results and deciding what was acceptable.

The human approval gate is the most important example. The agent can identify a job posting and recommend it, but I must examine the complete evidence before approving it. During the controlled-failure test, a posting changed after the review card was displayed. The gate detected that change and refused the approval. This showed me why a recommendation should not automatically become an action.

The evaluation also showed the limits of automation. Although the system passed its technical tests, the held-out evaluation agreed with my finalized labels on only 21 of 30 cases. Some postings were proposed despite concerns about experience requirements. This means that passing tests does not necessarily make the recommendations reliable.

I also recognize that Claude Code wrote most of the tests and that AI suggestions contributed to the initial labeling. I cannot treat those results as completely independent evidence. My responsibility is to acknowledge those limitations rather than present the project as more reliable than it is.

For these reasons, I would keep human judgment over job suitability, approvals, interpretation of evaluation results and the final decision about how the system may be used. I am comfortable delegating implementation and repeatable checks to an agent, but I would not delegate accountability for the outcome.

