# SOURCES.md

## Started from (my earlier work)
- **JS4** `../js4-plan-evidence-memory/`. Copied into `src/` with their origin noted at the top of each file:
  - `src/jsa/net.py` (the policy import renamed to `js5.policy`);
  - `src/jsa/boards.py`;
  - `src/js4/textnorm.py` → `src/js5/textnorm.py`;
  - `readings.sponsorship` → `src/js5/readings.py`;
  - `config/claim-rules.json`, then changed in JS5 (APPROVAL §12);
  - `persona/priya-nair.resume.json`.
- **JS3** `../js3-filter-tool-score/`: `src/jsa3/filter.py` unchanged; `config/filter.json`, then changed in JS5 (APPROVAL §12).
- **JS2** `../js2-loop-tools-diff/`: the human-approve pattern, and the allow-list policy that JS4 reused.
- **JS1** `../js1-contract-and-watch/`: the never-list (CONTRACT.md:79-85).

## Data
- **Live board data:** Greenhouse public Job Board API (`boards-api.greenhouse.io`) for anthropic and hubspotjobs, and the Ashby public posting API (`api.ashbyhq.com`) for notion. Fetched 2026-12-10; raw responses with SHA-256 are under `runs/*/raw/` and `runs/*/trace.json`.
- **Saved data:**
  - JS4 day-2 LIVE run 2026-11-30, REPLAYED for F1 and as evaluation-set sources;
  - JS3 content run 2026-11-26, as evaluation-set sources for E1/E2;
  - JS4's planted posting B (`scripts/p2_injection.py`), SEEDED for E8.
- **Persona:** Priya Nair, the fictional example from the Reallocation Engine (https://github.com/nikbearbrown/the-reallocation-engine), via JS4.

## Course material
- Chapters 13–15: `chapters/13-evaluation-and-approval-gates.md`, `14-governance-and-ethics.md`, `15-supervised-capstone.md` on the course repo's main branch.
- A Claude Code subagent extracted their requirements into [notes/CHAPTER-REQUIREMENTS.md](notes/CHAPTER-REQUIREMENTS.md), with approximate line numbers.
- The assignment brief: `assignments/assignment-js5-the-gate-the-register-and-the-supervised-run.md`.

## Claude
- **Claude Code (Opus 5.5, `claude-opus-5-5`)**, in VS Code, 2026-12-10. It did all of the following:
  - read the chapters (via a subagent) and surveyed JS1–JS4 (via a subagent);
  - drafted the question sheets with ★ options;
  - wrote APPROVAL.md, REGISTER.md and the evaluation set from Mayank's answers;
  - wrote all code and tests;
  - ran every command except the two `decide` commands;
  - drafted the packet, the claims graph and the options for the decision, transfer, FRICTIONAL and sign-off.
- **The reviewer (A1)** is Claude Opus 5.5 via `claude -p`, read-only. Its prompt and unedited response are saved in [review/](review/); it ran on 2026-12-14T03:09Z (2026-12-13 ET) on the frozen commit `d043da90`.
- **Estimate of who wrote what:**
  - code: about 100% Claude Code (JS5 files), plus about 485 lines reused unchanged or lightly changed from JS3/JS4, which Claude Code also wrote in earlier sessions;
  - decisions: all Mayank's;
  - documents: drafted by Claude Code; the decisions, judgments and quoted words are Mayank's. The 2026-12-10 design answers were `all★` on Claude Code's options (kept as recorded); the 2026-12-13 answers are his own words.

## After submission (2026-12-14)
Claude Code made the post-submission gap fixes from the review findings and Mayank's 2026-12-13 verdicts (APPROVAL §12 changes 3–5; packet/audit-note.md). It wrote the code, the tests (written first) and the second evaluation set (`eval/EVAL_SET_v2.json`), and its predictions. Mayank has not reviewed these yet.

## What I did (Mayank)
- Answered every design question: `all★`, then rule 3, the five fill-ins, the timestamp revision, SF/Boston, and the H-1B and NYC fixes ([notes/answers-chat-2026-12-10.txt](notes/answers-chat-2026-12-10.txt), [notes/f1-chat-2026-12-10.txt](notes/f1-chat-2026-12-10.txt)).
- Ran both `decide` commands myself in my terminal: the F1 trigger and the recovery approval, after reading the review sheet.
- On 2026-12-13, after TA feedback on JS3/JS4 about choosing from options, answered open questions in his own words, with no options: audit predictions, his reasons for each design choice (APPROVAL §13), FRICTIONAL a–f, a verdict on each of the 14 review findings, the Gap Account, the decision (Defer, against Claude Code's Narrow recommendation) and the sign-off ([notes/answers-chat-2026-12-13.txt](notes/answers-chat-2026-12-13.txt)).
- Checked one dead posting in a browser himself ([notes/browser-check-mayank-2026-12-13.txt](notes/browser-check-mayank-2026-12-13.txt)).
