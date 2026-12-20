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
- 2026-12-11: offered multiple-choice options in chat for APPROVAL §1–3, §6, §7 and the failure to trigger (Arundhati picked; the
  reasons are hers). Wrote and tested `jsagent5/gate.py` (tests first: logs 02 → 03), `jsagent5/evaluate.py`,
  `eval/cases.json` (picked the cases from the saved snapshots after my §5 categories; 3 SYNTHETIC), `run.py`,
  `jsagent5/workplace.py` + survey (tests first: logs 05, 06, 07), the casebook text in CONTROLLED-FAILURE.md (facts from
  the logs; the field 5 observation is Arundhati's, from her browser). Ran every command marked "run by Claude Code" in `evidence/runs/` and
  `evidence/eval/`. Never recorded a decision: every line in `approvals/approvals.jsonl` was typed by Arundhati at her terminal. (Claude ran
  `decide` twice only to see it refuse: once with no terminal on a dummy path, 2026-12-11 ~14:24 ET, and one attempt to
  script a terminal for a refusal log was blocked by Claude Code's permission check and not retried.)

- 2026-12-11 (after the review): ran the read-only review as a fresh subagent (`evidence/review/01`), wrote the
  reproduction script, the tests for F1/F2/F8b before the fix (log 08), the fix (gate G6, G7, `jsagent5/live.py`,
  case-sensitive acronyms; log 09), evaluation run 3, claim-graph C13/C14. Arundhati judged the findings, reproduced
  F1/F2/F8b herself, chose which to fix ("yes go ahead") and chose persona wording for F7.

## Other AI tools
- **ChatGPT** (2026-12-11): helped me draft and organize the workplace review text in
  `evidence/workplace/REVIEW-arundhati-2026-12-11.md`. The workplace review decisions were mine; I reviewed the findings and decided what to accept, modify, or defer.
- **ChatGPT** (2026-12-11): the three review predictions in `packet/audit-note.md` §1 — I wrote them; ChatGPT edited
  the wording (my words in chat: "wrote them; ChatGPT edited the wording"). Committed (`a7104187`) before any review ran.
- **ChatGPT** (2026-12-11): found the Northeastern data-classification sources for REGISTER.md (links carried
  `utm_source=chatgpt.com`) and wrote the one-line public-vs-personal summary I pasted.
- **ChatGPT** (2026-12-11): helped with the Gap Account in `packet/audit-note.md` §4 (my words in chat: "yes ChatGPT
  helped with the Gap Account").
- **ChatGPT** (2026-12-11): also helped with the "initial assessment" table of findings (audit-note §3), the §4 draft
  classification table, the Prediction 3 "keep" reply, the APPROVAL Revisions paragraph, and the REGISTER.md text
  (labels, retention, §2–5); the decisions in REGISTER are mine. (Answered "Yes" for each in a list I pasted 2026-12-13.)
- APPROVAL reasons (§1–7): **yes, ChatGPT helped** (Arundhati, 2026-12-13: "yes to all"; this
  replaces the "No evidence of ChatGPT assistance" line in the list I pasted earlier).
- In general (my words, 2026-12-13): I did the work and made the decisions myself. ChatGPT helped me where needed with organizing, clarifying, and polishing some of the wording, but the actual experiences, decisions, testing, and final choices were mine.

## What I did
I reviewed the workplace classification results, checked the remaining disagreement, and considered the review recommendations. I made the final decisions on what to retain, change, and document based on the evidence.
