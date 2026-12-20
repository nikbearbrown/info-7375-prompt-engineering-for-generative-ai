# Sources — WorthLoop

**Author:** Prasad Shinde
**Date:** 2026-12-19

## 1. Course material

- [Final project assignment](../../../assignments/assignment-final-project.md):
  deliverables, evaluation requirements and grading criteria.
- [Chapter 15 — Supervised Capstone](../../../chapters/15-supervised-capstone.md):
  the ten-document packet and evidence chain.
- [Course AI policy](../../../prerequisites/ai-policy.md):
  responsible AI assistance, attribution and student accountability.
- [Frictional](../../../prerequisites/frictional.md):
  the process log and documentation audits.
- [GitHub submission requirements](../../../prerequisites/github-submission.md):
  submission and commit traceability.

## 2. Earlier coursework

WorthLoop builds on my own earlier course projects rather
than starting from a new codebase.

| Assignment | Contribution to the final project |
|---|---|
| [JS1](../js1-contract-and-watch/SOURCES.md) | Initial contract, job-board watcher and corpus |
| [JS2](../js2-loop-tools-diff/SOURCES.md) | Agent loop, permission policy, budgets and state comparison |
| [JS3](../js3-filter-tool-score/SOURCES.md) | Filtering rules, evaluation, MCP server and sealed sets |
| [JS4](../js4-plan-evidence-memory/SOURCES.md) | Dependency planning, evidence checks and persistent memory |
| [JS5](../js5-gate-register-run/SOURCES.md) | Approval gate, data register and supervised execution |

The final project starts from JS5 commit c292bad, as
recorded in [FINAL_CONTRACT.md](FINAL_CONTRACT.md).

## 3. External references and data

- Greenhouse and Ashby public job-board APIs supplied
  the postings used in the project.
- The Model Context Protocol specification informed
  the MCP server inherited from JS3.
- The instructor's Lectern project served as a reference
  for API URL patterns and request behavior. No Lectern
  source code was copied.
- Northeastern University's Policies 702 and 125 informed
  the classification of personal information in
  [REGISTER.md](REGISTER.md). The policies were read on
  2026-12-05, as recorded there.

My November film research examined career-ops, AP2,
AsAsked and Mandate Shield. The original references,
research dates and limitations are documented in the
[film sources](../final-film-job-search-agent/SOURCES.md).

These were research references, not implementations
integrated into WorthLoop. I did not benchmark WorthLoop
against them.

Alex Rivera is a fictional persona. Constructed postings
and test fixtures are identified separately from real
posting data and the sealed evaluation.

## 4. My contributions

My responsibilities included:

- Defining the project scope and permission boundaries.
- Deciding the contracts and expected test outcomes.
- Writing predictions before the corresponding runs.
- Labeling the held-out evaluation data.
- Reviewing application claims and authorizing or
  refusing packets.
- Running verification commands and reviewing results.
- Organizing the stranger run and evaluating its findings.
- Ruling on audit findings and making the NARROW decision.

My decisions and their supporting evidence are recorded
in [DECISIONS.md](DECISIONS.md),
[PREDICTIONS.md](PREDICTIONS.md),
[FRICTIONAL.md](FRICTIONAL.md) and the
[final contract](FINAL_CONTRACT.md).

## 5. AI assistance

Claude.ai assisted with planning, critique, document
drafting, evaluation judgments and commit reviews.

Claude Code implemented the seven recorded builds:

| Build | Checkpoint | Contribution |
|---|---|---|
| 1 | FINAL-CP5 | Final labeling and seal verification |
| 2 | FINAL-CP9 | MCP approval boundary |
| 3 | FINAL-CP14 | Held-out evaluation tools |
| 3b | FINAL-CP20 | Judge-response checker correction |
| 4 | FINAL-CP26 | Packets, handoff and Python compatibility |
| 5 | FINAL-CP39 | Prefers/requires evaluation pair |
| 6 | FINAL-CP65 | Offline verifier and prompt corrections |

The build prompts and reports are preserved in
[review/](review/). Claude Code also drafted the README
and nine inherited document summaries.

An additional OpenAI assistant helped consolidate project
records into packet documentation, draft audit and
reflection wording, review references and prepare
verification and commit instructions.

The assistance did not transfer approval or release
authority. I made the final project decisions and remain
responsible for the submitted material.

## 6. Tools and licenses

- Python 3.11 or newer, using the standard library.
- unittest for automated testing.
- Git for version control and checkpoint evidence.
- Frictional v0.2.0 for documentation audits.
- Claude and Claude Code for development and review.

WorthLoop has no third-party Python package dependencies.

The course repository contains an
[MIT License](../../../LICENSE), copyright 2026
Rohit Ghumare. I retained the existing repository
license rather than introducing a separate license for
this folder.

The standalone project ZIP does not include the parent
LICENSE file. This remains a documented limitation.

Tools and media dependencies used for the earlier film
are documented in that film's sources. They are not
runtime dependencies of WorthLoop.

## 7. Final demo — 2026-12-19

I recorded and narrated the final demonstration in Loom using a
disposable copy of WorthLoop and constructed job-board responses.
The OpenAI assistant helped rehearse the commands, correct clear
transcription errors and prepare embedded captions using FFmpeg
and Pillow. The recording retains my original narration. The
captioned MP4 will be submitted through Canvas, not GitHub.
