# SOURCES.md

## People and AI systems that contributed

- **Siddi Kommuri**: every decision and judgment, saved verbatim with times (APPROVAL.md, REGISTER.md, the
  controlled-failure prediction and recovery decisions, gate decisions, evaluation-set choices, audit predictions).
- **Claude (Claude Code, model claude-opus-5-5)**, in this session: the code, tests, packet index pages, README,
  evidence write-ups and the claim graph, under Siddi's decisions.
- **Claude, model claude-sonnet-5-5, via the Claude Code CLI**: every posting judgment (`prompts/judge_v1.md`); raw
  outputs under `runs/` and `evidence/evalset/*/claude/`.
- **Claude, model claude-opus-5-5, a separate fresh Claude Code session**: the independent reviewer
  (`evidence/audit/reviewer-findings.md`, prompt in `evidence/audit/reviewer-prompt.md`).
- **ChatGPT (OpenAI)**, used by Siddi outside this repository. Siddi's statement, verbatim (10:03 ET):
  > ChatGPT assisted with REGISTER.md, the controlled-failure prediction, approval reasoning, . Its Stripe location claim was removed because the supporting evidence was not preserved.

  Where that shows in the record: REGISTER.md and CONTROLLED-FAILURE.md carry provenance headers; Siddi's pasted
  reviews at 07:38–07:44 ET (not recorded as Siddi's) and the three-city claim removed as C18
  (`evidence/CLAIMS-GRAPH.md`). No ChatGPT output is quoted as Claude output anywhere.

## Data sources (public; read-only GET, allow-listed)

- Greenhouse Job Board API, board `stripe`: https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true (list) and `/jobs/<id>` (per-posting lookup)
- Ashby public job posting API, board `notion`: https://api.ashbyhq.com/posting-api/job-board/notion
- SmartRecruiters public postings API, company `Canva`: https://api.smartrecruiters.com/v1/companies/Canva/postings (list) and `/postings/<id>` (lookup)
- Collections saved under `data/collections/`; JS3's day-1 collection is read from `../js3-filter-tool-score/`.

## Earlier work reused

- JS1 `../js1-contract-and-watch/` (persona, contract, the years rule, action surface), JS2
  `../js2-loop-tools-diff/` (loop gates), JS3 `../js3-filter-tool-score/` (filter v1.1), JS4
  `../js4-plan-evidence-memory/` (the watch pipeline, plan, memory).

## Course material

- The JS5 brief: https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/assignments/assignment-js5-the-gate-the-register-and-the-supervised-run.md
- AI policy video, as the course requires on every graded brief:
  [AI Policy for Professor Bear's Courses | Using AI Responsibly in Class](https://youtu.be/8Ut0Cdl6vMw?si=9w3aEpt1ZyAR4Kiz)

**Siddi's clarification (10:10 ET, pasted, verbatim):**
> Does "approval reasoning" mean the 07:46 answer?
>
> Yes. It includes the 07:46 approval reasoning about Radar's ML relevance, Revenue's analytical responsibilities and the location discrepancy. It also includes ChatGPT's later recommendation to approve the rebuilt Revenue-only seeded proposal.

So both approval notes in `evidence/approvals/approvals.jsonl` (12:48:21Z and 13:54:11Z) rest on reasoning ChatGPT
assisted with; Siddi ran both `decide` commands (`evidence/review/2026-12-13T11-29-30Z-siddi-review.md`,
`CONTROLLED-FAILURE.md`).
