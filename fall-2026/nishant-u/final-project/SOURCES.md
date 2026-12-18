# SOURCES — Final Project (nishant-u)

*Final-project sections drafted by Claude Code on 2026-12-18 from the commits and records, for Nishant U to
check. The JS5 SOURCES text (Nishant U's) is kept at the end as committed.*

## Sources used

- My JS5 agent, branch `nishant-u-js5`, commit `58329bed`. It contains JS1–JS4, and was copied by
  `git archive` into this folder (commit `df100bc7`, with the Faire address redacted).
- The Final Project brief (`assignments/assignment-final-project.md`) and course chapters 13–15 in this
  repository.
- My October pitch: `fall-2026/nishant-u/final-project-film/PROJECT-BRIEF.md` (commit `aed18efc`).
- Public board responses: run r7 on 2026-12-12 (`runs/2026-12-12-r7-live/`), and the held-out captures on
  2026-12-17 (`runs/2026-12-17-heldout-c1/`, `-c2/`). They are saved verbatim except for replaced email
  addresses ([REDACTION.md](REDACTION.md), [heldout/LOG.md](heldout/LOG.md)).
- Priya Nair's synthetic profile (Reallocation Engine, `search/examples/priya-nair`, commit `d08afdd`), used
  as `data/resume.example.json`.
- The TA's ruling that the Faire employee's address in raw bodies is another person's personal data
  ([REDACTION.md](REDACTION.md)).

## What I did (from the records; Nishant U to confirm or correct)

- Wrote [RUBRIC.md](RUBRIC.md) before seeing any held-out posting (commit `48bb4f5e`). Its header says
  claude.ai asked the questions and grouped the answers, and the wording is Nishant U's.
- Decided the held-out sizes (first 35, then 20 as 10/6/4 with no top-ups), the label → verdict mapping, the
  allow-list amendment for Stitch Fix and Rent the Runway, and reusing the one capture. These decisions are
  recorded in [heldout/RULES.md](heldout/RULES.md) and the [PLAN.md](PLAN.md) amendment of 2026-12-17.
- Labelled all 20 held-out postings blind (`heldout/kit-20/answers.csv`, commit `37d9ce5c`), and chose to
  convert the file from Windows-1252 to UTF-8.
- Wrote [CONTRACT-FINAL.md](CONTRACT-FINAL.md), including the 2-of-20 guess, before the code for features
  A–E (commit `0b41e182`). *(Revised 2026-12-18, final audit A4. Before: "before any new code".)*
- Made the controlled-failure prediction and every decision in it (refusal of 6, `d-2026-12-17-01`, the
  SIMULATED recovery batch), the predictions P1–P3 for the final audit, and the
  verdicts on its 41 findings (2026-12-18).
- Chose how to fix the redaction fallout: a test that checks absence, and an old → new hash mapping.
- **TO BE WRITTEN BY NISHANT**: anything missing here, and the controlled-failure prediction and decisions
  once they happen.

## What Claude contributed

- **Claude Code** (model `claude-opus-5-5`), in this folder:
  - Wrote all final-project code and tests, test files committed before their code, except `51db9ed4`
    (test and code together) and the A6 tests, which characterise existing code: `heldout/`
    (`touched.py`, `capture.py`, `kit.py`, `evaluate_final.py`), `agent5/recheck.py`, the propose-time
    authorization in `agent5/proposal.py`, `agent5/review_page.py`, `agent5/final_judge.py`,
    `agent5/replay_fallback.py`, and the changes to `agent5/cli.py`, `agent5/gate.py` and `agent4/policy.py`.
  - Did the redaction and wrote [REDACTION.md](REDACTION.md).
  - Wrote the held-out rules files from Nishant U's decisions.
  - Ran the live held-out capture (5 GETs, 2026-12-17), built the kits, ran the deliberate-failure cases
    and ran the held-out evaluation once.
  - Ran the controlled-failure dry run in a temporary copy, which found the whitespace bug, then fixed it.
  - Ran the clean-clone test, twice (at `824aaa5a` and `e7076fd7`).
  - For the final audit (2026-12-18): built the prompt and ran the one fresh read-only review
    (`claude -p --tools ""`); checked the facts behind A3 and D1 before Nishant U's verdicts were entered;
    made the revisions Nishant U chose (A5 labelling, A6 tests, the relabelling of the known cases by
    RUBRIC.md's rules, committing the sealed mappings, the dated doc revisions). Its D6 commit (`80c905c0`)
    broke a test, which it had not run first; fixed in `e22c6588`.
  - Drafted [DELIBERATE-FAILURES.md](DELIBERATE-FAILURES.md) (the cases and their expected results),
    [EVALUATION-FINAL.md](EVALUATION-FINAL.md), [CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md),
    this README, the packet's final-project updates, [STRANGER-RUN.md](STRANGER-RUN.md),
    [DEMO-SCRIPT.md](DEMO-SCRIPT.md) and the FRICTIONAL drafts.
  - Found and disclosed its own mistakes. For example, the 35-kit commit (`90cbaef2`) went through while the
    tool showed it as rejected, which Claude Code reported in the session, and after the evaluation run it re-rendered the report's
    wording from the saved JSON (noted in EVALUATION-FINAL.md).
- **claude.ai**: helped Nishant U write RUBRIC.md, by asking questions one at a time (RUBRIC.md header).
- **claude.ai** (2026-12-18): suggested a grouping of the verdicts on the 41 final-audit findings. Nishant U
  reviewed the grouping and decided every verdict (packet/audit-note.md).
- **TO BE WRITTEN BY NISHANT**: any other Claude use (for example claude.ai drafts of CONTRACT-FINAL.md or
  prompts), and what you accepted, modified or rejected.

## Third-party code and licenses

- No third-party packages: Python 3.12 standard library only.
- The course repository is under its [LICENSE](../../../LICENSE) (MIT) and [ATTRIBUTION.md](../../../ATTRIBUTION.md).
- Board responses are public API output from Greenhouse and Ashby job boards. They are kept for this course
  record only. The read policy is in [PLAN.md](PLAN.md#permissions-23).

---

## JS5 SOURCES (Nishant U's, 2026-12-12, kept as committed)

### Sources used
- My JS4 (branch nishant-u-js4, be526d4), which contains JS1–JS3, copied unchanged.
- Course chapters 13–15 and the JS5 brief in this repository.
- Live public board responses fetched 2026-12-12 (run r7), saved verbatim under runs/.
- Priya Nair's synthetic profile (Reallocation Engine, search/examples/priya-nair, commit d08afdd).

### What I did
- Wrote and approved APPROVAL.md and REGISTER.md before the gate code, the evaluation set's expected outcomes, and the controlled-failure prediction before the trigger.
- Refused E10 from the first batch; approved d-01; ran the live trigger and apply myself; revoked d-01; read cf124dba's full description, approved d-02 and applied it; deferred the 14 unreviewed entries.
- Wrote my audit predictions before the review, judged all 41 findings, and wrote the Gap Account, the NARROW decision and the transfer reflection.
- My reviews relied partly on Claude's summaries (audit A1).

### What Claude contributed
- Claude (claude.ai): drafted APPROVAL.md, REGISTER.md, the controlled-failure prediction, the evaluation set, my audit predictions, suggested verdicts on the 41 findings, the Gap Account, decision and reflection drafts, and summaries of the review batches; I checked and approved them.
- A fresh Claude session (claude -p, no tools, session a55650ad…): the audit review (packet/review/).
- Claude Code: wrote agent5/, the link checker and all JS5 tests (tests first); ran propose, evaluate, the offline checks, the D4 sandbox demo and the mutant report; drafted FINAL-REPORT.md, CLAIMS.md, the packet documents, the audit-note sections marked as Claude's, README.md and FRICTIONAL.md; found the E1 attribution issue, the apply-uses-old-hashes gap, the unlogged refusal and its own first-draft mistakes.
