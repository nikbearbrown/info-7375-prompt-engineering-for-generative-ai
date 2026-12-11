# SOURCES — Job-Search Agent 5

## My earlier work reused
- `../js3-filter-tool-score/` (filter v1.1, FILTER.md rules, persona), `../js4-plan-evidence-memory/` (collector,
  checks, memory, live 2026-11-30 snapshot), `../js2-loop-tools-diff/`, `../js1-contract-and-watch/`.

## What Claude Code (claude-opus-5-5) contributed
- 2026-12-03: question-only skeletons for APPROVAL.md, REGISTER.md, CONTROLLED-FAILURE.md, FRICTIONAL.md; the
  APPROVAL.md §0 starting structure; the REGISTER.md §1 file list (facts only, no labels).
- 2026-12-04: copied my JS3 filter + JS4 collect/claims/checks unchanged (`data/raw/PROVENANCE.md`); wrote
  `jsagent5/proposal.py` (snapshot → filter → checks → proposal, no approval logic) and 6 fixture tests
  (`tests/test_proposal.py`, log `evidence/logs/01-proposal-tests.txt`). Not run on real data before APPROVAL.md.

- 2026-12-04 note: `proposal.py` was written BEFORE APPROVAL.md existed (disclosed in its docstring). The gate code came
  after my APPROVAL commit `3f6c3e4e`.
- 2026-12-11: offered multiple-choice options in chat for APPROVAL §1–3, §6, §7 and the failure to trigger (I picked; the
  reasons are my words). Wrote and tested `jsagent5/gate.py` (tests first: logs 02 → 03), `jsagent5/evaluate.py`,
  `eval/cases.json` (picked the cases from the saved snapshots after my §5 categories; 3 SYNTHETIC), `run.py`,
  `jsagent5/workplace.py` + survey (tests first: logs 05, 06, 07), the casebook text in CONTROLLED-FAILURE.md (facts from
  the logs; field 5 observation is mine). Ran every command marked "run by Claude Code" in `evidence/runs/` and
  `evidence/eval/`. Never ran `decide`: every decision in `approvals/approvals.jsonl` was typed by me at my terminal.

## Other AI tools
- **ChatGPT** (2026-12-11): helped me draft and organize the workplace review text in
  `evidence/workplace/REVIEW-arundhati-2026-12-11.md`. I chose the verdict (keep the fix, keep stripe:8352150 as a
  negative case, treat the API gap as an evidence-source limitation).
- **[ARUNDHATI]** anything else ChatGPT (or another tool) helped with — which file, what it did

## What I did
- **[ARUNDHATI]**
