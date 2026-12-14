# SOURCES — Job-Search Agent 5

## What this started from

| Source | What was used | How |
|---|---|---|
| **My JS4** (`../js4-plan-evidence-memory/`, on `main`) | `js3/`, `js4/`, `config/budgets.json`, `config/sources.json`, `filter/`, `persona/`, `state/`, `plan/`, `PLAN.md` | **Copied byte-identical** on 2026-12-12 (42 files at 09:50:37 UTC, then `plan/` and `PLAN.md`; `cmp` found 0 differing, `evidence/TIMELINE.md` rows 1 and 4). Not edited. `state/` then moved on with day 5 (memory v8 → v10), as the JS4 pipeline does on every run. |
| JS4's saved runs | `../js4-plan-evidence-memory/runs/2026-11-28T16-56-52Z-day1-seeded/` (raw board responses of 2026-11-17) and `…day4-live/` | Read, not copied: the source of the stale-clock plant (`CONTROLLED-FAILURE.md`) and of REAL evaluation items (`evalset/postings.jsonl`, `source` field) |
| My JS1–JS3 | JS1 `CONTRACT.md` and `ACTION-SURFACE.md`; JS2 `GATE.md` §5; JS3 `FILTER.md`, `AUDIT.md` §2 | Read and linked from `packet/`; every link is checked by `python3 -m js5.packet check` |
| **The Reallocation Engine** and **Madison** | — | not used |
| Course **Chapters 13–15** (repo `chapters/`) | <ul><li>Ch. 13: the approval predicate, fingerprint, expiry, recheck, refuse/defer/escalate, the skip rate and the attention budget;</li><li>Ch. 14: the register's seven fields and its validator contract (exact-int retention, review-required classes, external writes need "external action approval");</li><li>Ch. 15: the ten-document packet, `validate_packet`, the claim graph, the audit note and Gap Account, and the sign-off block.</li></ul> | Read by Claude Code itself on 2026-12-12 from the course repo (`origin/main`). `js5/register.py` and `js5/packet.py` follow the chapters' contracts; they are re-implementations, not copies. |
| The JS5 assignment text | requirements, honesty rule, submission list | Canvas text, pasted by Omkar, and `assignments/15-supervised-capstone.md` in the course repo |

**Public data:** the board APIs of Klaviyo, HubSpot, Toast, Datadog, Webflow (Greenhouse); Linear, Webflow (Ashby); and Spotify (Lever). These are read-only GETs to the three allow-listed hosts, with no login, under each ATS's public job-board API. Posting text is stored only as the raw public bytes under `runs/` and `evidence/outputs/demo-fetch/`. `REGISTER.md` §1 lists what is kept and when it is deleted.

**Not used, on purpose:** Omkar's real résumé, contacts, tracker and conversation transcripts. The persona is the fictional Aarav Patel from JS1.

## What Claude contributed

**Claude Code** (CLI 2.1.292, model **claude-opus-5-5**), in sessions on 2026-12-12 and 2026-12-13, wrote:
- every new JS5 file in this folder: `APPROVAL.md`, `REGISTER.md`, `CONTROLLED-FAILURE.md`, `CLAIMS.md`, this file, `FRICTIONAL.md` Part 2, the code in `js5/`, the tests and mutants, `config/gate.json`, `register/register.json`, the evaluation set and the ten packet documents (except the [Omkar] parts);
- ran every run, check and trigger listed in README "What ran" except the ones that table marks as Omkar's (his `decide`, his `check --live`, `omkar_scenarios.py`, the controlled-failure reproduction and `js5.review`).

Omkar's request: solve the assignment "as per requirements", then he pasted the assignment text. His own parts are marked **[Omkar]** and are listed at the end of the README.

| Claude, in what role | What it did | Where it is | Independence |
|---|---|---|---|
| Claude Code (author) | wrote and ran everything above; froze its own predictions (approval note, controlled failure, audit) before the work they predict | this folder; `evidence/TIMELINE.md` | — |
| **claude-sonnet-5-5** through `claude -p` (the JS4 pipeline's generator) | day 5's posting summaries, run narrative and probe: **7 calls, $0.132** | `runs/2026-12-12T09-57-52Z-day5-live/**/claude/`, each with prompt, reply, date and cost | it is the **generator**; `js4/checks.py` checks it. **The gate never calls a model.** |
| **claude-sonnet-5-5** through `js5.review` (the audit reviewer) | **run once by Omkar** at 2026-12-13T22:08:34Z, after his three predictions were in `packet/audit-note.md` §2: 8 findings, $0.2051986 *(row updated by Claude Code, 2026-12-13)* | `review/REVIEW-2026-12-13T22-08-34Z.json` and `.md`, verbatim | same model family as the author: **not** a second person. Omkar judges each finding |
| **Claude subagent** started by Claude Code (TA-style review), 2026-12-13 ~22:46Z | graded the folder read-only against the assignment, at Omkar's request for an end-to-end test; its defects were fixed by Claude Code (FRICTIONAL Part 2 row 19) | `evidence/outputs/ta-review-subagent-2026-12-13T22-46Z.md` (condensed, not verbatim) | same model family as the author: **not** a second person |
| **claude-sonnet-5-5** through `js5.review`, a **second** call | run by Claude Code **by mistake** at 2026-12-13T22:47:59Z, while running every README command in a temp copy: 8 findings, $0.284. Not Omkar's review; he has not judged it | `evidence/outputs/review-second-run-claude-2026-12-13T22-47-59Z.md`, verbatim | same as above |

**Who decided what.** Claude Code chose the gate's rules, the evaluation set, the expiry (24 h), the attention budget (8) and the authorization lexicon. These are proposals, not Omkar's settings, until he confirms or changes `config/gate.json` (README, "Driver's seat"). *(Update by Claude Code, 2026-12-13: Omkar reviewed and kept every value in `APPROVAL.md` §10, so they are now his confirmed settings; the authorization lexicon and the evaluation set are still Claude Code's choices.)*

- **[Omkar] (2026-12-13):** I used Claude Code (`claude-opus-5-5`) to build and scaffold the JS5 gate, tests, register, evaluation set, and initial packet drafts and apply my requested edits (while `claude-sonnet-5-5` wrote the JS4 posting summaries and ran the `js5.review` audit prompt), whereas I wrote my predictions first, ran `tests/omkar_scenarios.py`, `js5.gate check --live`, `js5.gate decide`, the stale-proposal reproduction, and `js5.review` myself, opened the 404 URL in my browser, approved `4aae4cb3` at my terminal, and wrote all `[Omkar]` sections, audit judgments, and sign-off decisions.
