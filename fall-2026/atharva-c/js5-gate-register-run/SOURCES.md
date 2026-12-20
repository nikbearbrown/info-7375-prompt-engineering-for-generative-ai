# SOURCES.md — JS5

## Code and data I started from

| Source | What I used | How |
| :--- | :--- | :--- |
| My JS4 (`../js4-plan-evidence-memory/`, branch `js4-plan-evidence-memory`, commit `30d4891`) | `agent/`, 62 tests, `labels/`, `boards.json`, `budget.json`, `plan.json`, `state/` (memory v2), `notes/`, `seed/`, and the Nov 30 runs in `out/` | Copied in `f223640`. Changes since are visible in `git log -p` (README > Starting point) |
| My JS3 hand labels (`labels/dev.csv`, `labels/heldout.csv`) | 79 of the 85 evaluation-set rows, with my original reasons | `evalset/should_skip.csv`. Categories assigned by a rule, not by me |
| Greenhouse Job Board API and Lever Postings API (public, no key) | Board lists; single-posting pages for liveness and recheck | GET only, allow-listed. On Dec 7: 3 board GETs, 20 liveness GETs, 8 + 14 recheck GETs |
| Reallocation Engine, Madison | Not used | Nothing in JS5 writes about me |

## What Claude contributed (Claude Code desktop, Opus 5.5, session of 2026-12-06/07)

| Part | Claude | Me |
| :--- | :--- | :--- |
| Plan for JS5 | Proposed the order (APPROVAL first, tests first, prediction before the live run) | Chose the branch. *In my words (2026-12-11):* Picked the 3 boards (Affirm, Robinhood, Wealthfront) and the 8-item batch size, reviewed and approved batch 1 manually, and decided to document the persona-unbound fingerprint as a stated limit instead of changing code before the deadline. |
| `APPROVAL.md`, `REGISTER.md`, `CONTROLLED_FAILURE.md`, packet, `README.md`, `SIGNOFF.md` draft, `FRICTIONAL.md` session record | Drafted all of them | *In my words (2026-12-11):* Read through AUDIT_NOTE.md, CONTROLLED_FAILURE.md, FRICTIONAL.md, SIGNOFF.md, APPROVAL.md, REGISTER.md, and packet/10-transfer-reflection.md. I wrote my own rulings, controlled-failure prediction and reading, review timing, decision, and reflections, fixed wording where the drafts didn't match what happened (like the P9/P10 outcomes and the 25-minute review time), and used Gemini to help clean up the phrasing on my notes and rulings before reviewing them. |
| All new code in `agent/` and the verify v1.4 fix; 45 new tests (31 gate tests before the code, 3 relisted tests before the fix; 11 after their code) | Wrote them | *In my words (2026-12-11):* Checked the 1b27160 diff across agent/gate.py, agent/run.py, and agent/verify.py (accepted with reservation) and ran agent.approve, agent.gate, the controlled-failure runs, and the test/claimgraph/linkcheck scripts myself, without reading every single file in the repo line by line. |
| The evaluation set | Built it from my labels, added the 5 real 404s and 1 synthetic posting, and found `robinhood:8355577` | My labels are the judgment it rests on |
| Live run, trigger, demo, re-verification | Ran all of them on Dec 7 | — |
| Review | Launched a fresh Claude subagent with the prompt in `review/prompt-2026-12-07.md`. Its report is verbatim, with its date, in `review/` | *Rulings on each finding* |

Every Claude response shown in this folder is one actually received, with its date. Simulated approvals, the seeded demo and the synthetic posting are labeled where they are stored.

## Other AI tools

| Date | Tool | What it drafted | Where it is |
| :--- | :--- | :--- | :--- |
| 2026-12-11 | Gemini | Cleaned up the phrasing of my draft rulings on the nine review findings (all "genuine") and of my notes; I reviewed the result before it went in | `AUDIT_NOTE.md` section 3, "My ruling" column |
