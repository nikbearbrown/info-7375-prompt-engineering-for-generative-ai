# Sources

**Date:** December 17–18, 2026

Facts only. "Verified" means checked on December 17–18, 2026 against files and Git
history in this repository or against the local data folders named below.
Anything that could not be checked that way is marked **stated by Swathi**.

Checks against the private data and run folders outside the repository (the DOL
files, the slim extract, the ai-jobs clone, the pre-flight record and the run
folders under `~/INFO7375/data/final-project/`) were made by Claude Code and
reviewed by Swathi. They cannot be verified independently from the repository;
the repository holds only the hashes and summaries recorded from them.

## 1. DOL LCA disclosure data (FY2026)

| Item | Value | Basis |
|---|---|---|
| Source page | https://www.dol.gov/agencies/eta/foreign-labor/performance (LCA Programs, FY2026) | Verified: packet/DATA-BOUNDARY.md section 1 |
| Files | `LCA_Disclosure_Data_FY2026_Q1.xlsx` to `Q4.xlsx` and `LCA_Record_Layout_FY2026_Q4.pdf`, with SHA-256 values | Verified: packet/DATA-BOUNDARY.md section 1; the five files are in `~/INFO7375/data/final-project/dol/` |
| Download | by hand in a browser on December 10, 2026 (dol.gov refuses terminal downloads) | DATA-BOUNDARY.md section 1; download itself stated by Swathi |
| Terms | U.S. government work; no license file accompanies the downloads | **Stated by Swathi** |
| Raw files committed? | No | Verified: no `.xlsx` file is tracked in the repository |
| Slim extract committed? | No (`~/INFO7375/data/final-project/slim/lca_fy2026_slim.csv`, 553,859 rows, SHA-256 `7c4e3bb4652e0fc5fdb4943f9d28b38e4b5453fa8636f3039ded36d2405e4467`, labelled personal) | Verified: not tracked; DATA-BOUNDARY.md section 8; hash recomputed on December 17 |

The only committed CSV files are SEEDED synthetic fixtures (`fixtures/synthetic/`,
`fixtures/synthetic-recovery/`, `evaluation/fixtures/`).

## 2. ai-jobs repository (employer names and posting titles)

| Item | Value | Basis |
|---|---|---|
| Repository | https://github.com/nikbearbrown/ai-jobs | Verified: `origin` of the local clone `~/INFO7375/data/final-project/ai-jobs` |
| Snapshot | `data/jobs/2026-10-24/entry-level.csv` at commit `5c51503a` | Verified: evaluation/SPLIT-FREEZE.md; local clone at `5c51503a` |
| License | No LICENSE or COPYING file at `5c51503a` or at `cbb5861fd51a6f75d36377bc9dea055965962b61` (origin/main, committed December 15, 2026) | Verified with `git ls-tree` on December 17; the December 15 check is stated by Swathi |
| Permission to commit | The TA (Aravind Balaji) confirmed on December 15, 2026 that company names and job titles may be committed if no personal information is included | DATA-BOUNDARY.md section 8; the confirmation and the TA's full name are **stated by Swathi** |
| Selection files | `dev.csv` and `heldout.csv` stay outside the repository | Verified: not tracked; DATA-BOUNDARY.md section 8 |

Committed names from this source (verified by searching every tracked file for
the 60 selected employer names): two company names in
`evaluation/SPLIT-FREEZE.md` (exclusion review, commit `55099062`, December 15) and
three company names with their posting titles in `evaluation/GATE-DECISIONS.md`
(commit `6d9cc6f2`, December 17). No other selected employer name and no ai-jobs
row is committed.

evaluation/SPLIT-FREEZE.md, containing 2 company names, was committed locally on
Dec 15 at 20:48 EST, about 30 minutes before the TA's confirmation at 21:18 EST
(stated by Swathi). Nothing was pushed to GitHub until Dec 17, after the
confirmation. Verified: the commit time of `55099062` is 2026-12-15 20:48:48 -0500;
the reflog of `mine/final-project-swathi-e` shows the first push of this branch on
2026-12-17 at 18:06:11 -0500, and the branch does not exist on `origin`. (The
reflog covers pushes made from this local repository.)

## 3. Third-party software

Verified by parsing every import in `agent/`, `evaluation/`, `tools/` and `tests/`:

- `agent/`, `evaluation/`, `tests/`, `tools/split_labels.py`,
  `tools/search_dol.py` and `tools/preflight_isolation.py` use the **Python
  standard library only**.
- `tools/build_slim.py` (rebuilds the slim extract from the raw DOL Excel files)
  also uses **openpyxl** (version 3.1.5 installed locally; MIT License, per the
  package metadata).

No other package, model SDK or framework is used. Python versions used: 3.12.2
for all runs. The test suite also passed on Python 3.9.6 on December 18, 2026, in
the independent audit re-run (**stated by Swathi**) and in the builder's re-check
(verified: Claude Code ran all 219 tests with `/usr/bin/python3` 3.9.6, OK).

## 4. Claude model and CLI

| Item | Value | Basis |
|---|---|---|
| CLI | Claude Code 2.1.308 | Verified: `claude --version` before each live run; IMPLEMENTATION-FREEZE.md |
| Model | `claude-opus-5-5`, through `claude -p` with tools disabled | Verified by Claude Code from the private pre-flight record (run `20261217T031005Z`, summary SHA-256 `7ec4d157b4e68864c96952f93cefeb9a4394858fbbb83473aa4485fad7c4a09c`) and the private evidence of every live run; reviewed by Swathi |
| Live runs | SMOKE-LIVE-20261217T214845Z (synthetic, 5 calls), DEV-1 (20 calls), HELDOUT-1 (40 calls) | Verified by Claude Code from the private run folders, reviewed by Swathi; recorded in SMOKE-LIVE-RESULTS.md, DEV-1-RESULTS.md, HELDOUT-1-RESULTS.md |

All other runs (FAILCASES-1, RECOVERY-1, tests) used hand-written FIXTURE
responses, not Claude output.

## 5. Code reused from earlier assignments

Verified from agent/PROVENANCE.md and the Git history:

- JS4 (branch `js4-plan-evidence-memory-swathi-e`, commit `07bf7f9a`):
  `agent/policy.py` and `agent/formats.py` copied unchanged (commit `69a908b1`), then
  `policy.py` adapted; `agent/memory.py` copied unchanged, then replaced by
  `agent/state.py` (commit `23807b65`).
- JS5 (branch `js5-gate-register-run-swathi-e`, commit `651b1c2a`): `agent/gate.py`
  copied unchanged (commit `5d8e47f1`), then adapted to packet/GATES.md
  (commit `183485ab`); `agent/js3/` was copied only because the JS5 gate imported it
  and was deleted after adaptation.
- JS4 `agent/run.py`: only the `NetworkGuard` pattern was reused in
  `agent/model.py` (PLAN.md 8.14); `run.py` itself was not copied.

## 6. AI assistance and authorship

AI tools used: Claude Code (Opus 5.5), in the building session and in a separate
audit session, and Claude Chat (Opus 5.5). No ChatGPT or any AI tool other than
Claude Chat and Claude Code was used in this final project (**stated by Swathi**).

### Claude Code (Opus 5.5), building session

- Wrote the code and tests to Swathi's committed plans, in small steps, each
  approved by her before its commit. Verified for 30 of the 36 tracked Python
  files, which carry a "Written by", "Adapted by" or "Changed by Claude Code
  (Opus 5.5)" line. `tools/build_slim.py`, `tools/search_dol.py`,
  `evaluation/select_employers.py` and `tools/preflight_isolation.py` were also
  written by Claude Code (Opus 5.5) to Swathi's instructions; they carry no author
  line (**stated by Swathi**). `agent/formats.py` is the unchanged JS4 copy
  (section 5), and `agent/__init__.py` is a one-line package file without an
  author line.
- Implemented the post-freeze conflict-blocking correction (regression tests
  `275c5668`, fix `64d45abb`) to Swathi's decisions; see
  evaluation/POST-FREEZE-CHANGES.md.
- Drafted the factual records from run data and Swathi's instructions, each shown
  to her and approved before commit: LABEL-SPLIT.md, DEV-1-RESULTS.md,
  IMPLEMENTATION-FREEZE.md, HELDOUT-1-RESULTS.md, GATE-DECISIONS.md,
  FAILURE-CASES.md, SMOKE-LIVE-RESULTS.md, POST-FREEZE-CHANGES.md, README.md,
  agent/PROVENANCE.md and the fixture READMEs. Swathi's own text inside them (the
  tuning decision in DEV-1-RESULTS.md and the gate-decision reasons) is copied
  word for word.
- Summarized the stranger-run WhatsApp exchanges and Sachin's written feedback for
  the repository version of STRANGER-RUN.md; Swathi reviewed and approved it.
- Ran the automated checks: tests, file hashes, receipt integrity, run-record and
  commit-reference checks, and factual reviews of Swathi's documents against the
  records. Swathi reviewed the reported results; her review is not the same as
  performing every check herself.
- Rendered the demo video (README.md, "Demo recording") with Brutalist (Manim)
  and the Kokoro synthetic voice `af_heart`; its terminal panels are real
  captured output (2026-12-17 and 2026-12-18) and its employer examples are
  SEEDED synthetic data. **Stated by Swathi.**

### Claude Code (Opus 5.5), separate audit session

- Performed the independent read-only audit (at commit `8ffc6496`) and the re-audit
  (at commit `64d45abb`). Its findings and their handling are recorded in
  AUDIT-NOTE.md. What the audit session did is **stated by Swathi**; its reports
  are not in the repository.

### Claude Chat (Opus 5.5)

- Provided project planning advice, technical guidance, documentation suggestions
  and factual review. Wrote most of the prompts Swathi sent to Claude Code,
  suggested section outlines for her documents and fact-checked them. **Stated by
  Swathi.**
- Drafted the narration and beat sheet for the demo video (README.md, "Demo
  recording"); Swathi approved them. **Stated by Swathi.**

### Swathi Baba Eswarappa

- Drafted, organized and reviewed the project documentation with the AI
  assistance described above: BRIEF.md, PREMORTEM.md, PREDICTIONS.md (predictions
  and recorded outcomes), DATA-BOUNDARY.md, SELECTION-RULE.md, LABELLING-GUIDE.md,
  every PLAN.md section, GATES.md, ACTION-SURFACE.md, EVIDENCE.md (`e915f89b`),
  AUDIT-NOTE.md (`97826699`), FRICTIONAL.md (`223f363a`) and
  TRANSFER-REFLECTION.md (`4fed824a`). The AI assistance for each of the last
  four is as that document states. The commit messages record BRIEF, PREMORTEM,
  PREDICTIONS, DATA-BOUNDARY, SELECTION-RULE and LABELLING-GUIDE as "written by
  Swathi", PLAN, GATES and ACTION-SURFACE as "approved", and the outcomes as
  "recorded by Swathi". Authorship is **stated by Swathi**.
- Retained responsibility for the project decisions, the data selection, the
  final reference labels, the actual human-gate decisions, the acceptance of each
  correction and the final NARROW decision (TRANSFER-REFLECTION.md section 5). Her
  gate decisions are receipts with `decision_source: "human"`.
- The reference-label decisions are hers; LABEL-FREEZE.md records her approval of
  the labels on December 16, 2026. AI assistance was used while labelling
  (Claude Code validation scripts and counts; Claude Chat help interpreting
  evidence); it informed the labels but did not decide them. There was no
  second labeller (EVIDENCE.md section 2).
- Her own checks are listed in EVIDENCE.md section 4 and are **stated by
  Swathi**; checks performed by Claude Code are described as such above and in
  that section.
