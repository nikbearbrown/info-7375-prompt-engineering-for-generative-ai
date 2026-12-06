# SOURCES.md: what I started from, and who did what

## Started from

- **My JS2** (`../js2-loop-tools-diff`, copied via JS3): the network module (`src/jsa/net.py`: GET only, no redirects) and the board parsers (`src/jsa/boards.py`). Changes:
  - `net.py` now imports the JS4 policy;
  - the user-agent string.
- **My JS3** (`../js3-filter-tool-score`):
  - the filter `src/jsa3/filter.py` and `config/filter.json` = FILTER v0.2, unchanged;
  - the saved 2026-11-25 responses that day 1 replays, read-only;
  - the `claude -p` route (the JS1 API key returned 401 on 2026-11-25).
- **The JS2 policy, rewritten** as `src/js4/policy.py`:
  - kept: the exact-host allow-list, https and GET only, and symlink resolution;
  - changed after review C6: it writes the named state files, and reads the JS3 replay folder read-only;
  - a JS2 decision reopened: JS2 approved every state write by hand; JS4 uses the version rule (PLAN §9).
- **The Reallocation Engine** (`the-reallocation-engine` at `526e9f08`, 2026-10-21):
  - `scripts/ats/liveness-core.mjs`: three results (active / expired / uncertain), with 404/410 = expired. I ported that rule to the Greenhouse per-posting API, not the browser check;
  - Priya Nair's fictional profile `search/examples/priya-nair/profile.yml` (`needs_sponsorship: true`, F-1 OPT, OPT ends 2027-01-31).
- **Course Chapters 10–12** (`lessons/10…12`, read on 2026-11-30):
  - `order()` from Chapter 10, in `src/js4/plan.py`, with my runnability check added;
  - the Chapter 11 split: request accepted / executed / returned / verified (EVIDENCE-MATRIX);
  - Chapter 12's expected-version `Memory`, which I moved from a thread lock to a lock file so it works across two OS processes (`src/js4/store.py`).

## Data

- **Day 1 (REPLAY):** the responses my JS3 run fetched at 2026-11-26T02:20:27Z (21:20 ET on 2026-11-25). Each was SHA-256-checked against JS3's trace, and nothing was re-fetched.
- **Day 2 (live):** 2026-11-30 10:28–10:30Z, from the two allow-listed hosts:
  - 5 list GETs: 3 Greenhouse boards, Notion, and the Notion recheck;
  - 10 Greenhouse per-posting GETs (`?pay_transparency=true`).
- **Planted inputs:** all of these are labelled PLANTED or FIXTURE in their files.
  - the P2 injection postings, written by Claude Code;
  - the 632 → 699 summary copy;
  - every posting in `tests/`.

## Claude

**Claude Code (Claude Opus 5.5, 2026-11-30)** wrote, at my request:
- PLAN.md v0.1 and v0.2, from my JS2/JS3 decisions and the review; I made the choices (`notes/approval-chat-2026-11-30.txt`);
- the review prompt;
- the checks behind `review/VERIFY.md`;
- `config/claim-rules.json`;
- all code in `src/js4/`, `scripts/` and `tests/`;
- the PLANTED postings;
- the hand-check selection;
- drafts of EVIDENCE-MATRIX, STATE, WORKERS, this file, the README, and the SIGNOFF and FRICTIONAL option lists.

Claude Code ran every run listed here.

**Claude Opus 5.5 (`claude-opus-5-5`)** reviewed PLAN v0.1 as a **first reviewer**: `claude -p`, read-only tools, 2026-11-30T09:25:32Z. The response is verbatim in `review/claude-review-v0.1.md`.

**Claude Haiku 5.5 (`claude-haiku-5-5`)**, through the Claude Code CLI with no tools, wrote:
- the 60 claim responses (30 per day);
- the 2 narrations;
- the 2 P2 responses.

All are saved verbatim with UTC times (`runs/*/W-*/claims/`, `narration.json`, `runs/*P2*/claude-*.json`).

## What I did

- chose every ★ decision in PLAN v0.2, including the counterexample (C1), the premortem item to trigger (P1), the budgets and the phrase rules;
- gave my verdict on each of the reviewer's criticisms;
- approved the plan;
- _(pending)_ the hand-check labels, decisions E1–E3, which checks count as independent, the sign-off, FRICTIONAL, and running `review/run-review-commands.sh`.
