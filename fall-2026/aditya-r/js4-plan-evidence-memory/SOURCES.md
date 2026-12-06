# SOURCES — Job-Search Agent 4

## Starting point: my own JS3 and JS2, not the Reallocation Engine's code or Lectern

| Source                                                          | Revision                                                                                           | Used for                                                                                                                                                                                                                                                                                                                                         | How                                                                                                                                           |
| --------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| My JS3 `fall-2026/aditya-r/js3-filter-tool-score/`              | `a87097d` (tree `46d8511f…`, identical at `origin/main` `10292a07`)                                | `inherited/{rules,board,providers}.py`, 5 captures + `raw/CAPTURES.json`, the persona, the shortlist ids (`config/watchlist.json`)                                                                                                                                                                                                               | copied unchanged with `git show a87097d:…` (commit `5f90b7bd`); hashes in `inherited/MANIFEST.sha256` and `raw/CAPTURES.json`, all equal (E3) |
| My JS2 `fall-2026/aditya-r/js2-loop-tools-diff/`                | `a87097d` (tree `e15a54ed…`)                                                                       | `agent/net.py` (deadline-bounded GET, no redirects) → `inherited/net.py`; `agent/policy.py::check_request` → **adapted** as `js4/netpolicy.py` (per-job endpoint added; board must be configured); exit codes and the retry rule (GATE.md §4); the `state.py` save pattern, reproduced **as the planted wrong version** in the premortem control | `net.py` copied unchanged; the others re-implemented                                                                                          |
| The Reallocation Engine, `nikbearbrown/the-reallocation-engine` | upstream `522711db` (fetched 2026-12-06), `scripts/ats/liveness-core.mjs` (last changed `d08afdd`) | the idea that an HTTP 404/410 on the posting itself is evidence about that posting                                                                                                                                                                                                                                                               | **idea only, no code**. JS4 records it as an endpoint observation, not as "expired" (Δ1)                                                      |
| Lectern                                                         | —                                                                                                  | not used                                                                                                                                                                                                                                                                                                                                         | —                                                                                                                                             |

## Course documents read (2026-12-06)

- The JS4 brief: the Canvas page saved as a PDF, 4 pages.
- `prerequisites/ai-policy.md`, `frictional.md`, `github-submission.md` and `relative-quartile.md` at `origin/main` `10292a07`. These are unchanged since `7e5c3d0`.
- `AGENTS.md` (repository root) and `scripts/validate_course.py`, run as described in the README.

## External services and tools

- **The agent's only network requests** were HTTPS GETs on 2026-12-06 to `boards-api.greenhouse.io` and `api.ashbyhq.com`, within the approved allow-list and budgets: 4 board GETs, 3 reconnaissance GETs, 30 per-job GETs. Every body is saved under `raw/live/` with its sha256.
- **Claude Code made these, not the agent:**
  - `git fetch` of the course repository and of the Reallocation Engine;
  - two unauthenticated GitHub API reads (repository size and tree listing) to decide how to run the validator;
  - `pip install pytest==8.3.3` into the local and the clean-extraction venvs.
- **Claude Code CLI 2.1.310**, model `claude-opus-5-5`: the development assistant. **No model is called at runtime.**

## What Claude (Claude Code, Opus 5.5) contributed

| Date       | Part                                        | Claude Code did                                                                                                                                                                                                                                                                                 |
| ---------- | ------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-12-06 | Inspection                                  | Located JS1–JS3, created the worktree and branch, recomputed hashes, and scanned the captures read-only. The scans found S50's `isRemote`/`workplaceType` conflict, the "sponsor" false friends and the Amsterdam case.                                                                         |
| 2026-12-06 | PLAN.md v1 (`f5a8711d`)                     | Drafted it.                                                                                                                                                                                                                                                                                     |
| 2026-12-06 | First review (`8f4c601d`)                   | A fresh Claude Code subagent, given only the committed v1, the brief and the source files, reviewed v1. Its report is reproduced verbatim. The main session re-checked every observed claim, then drafted Δ1 and proposed Δ2.                                                                   |
| 2026-12-06 | PREMORTEM.md (`341fcba0`)                   | Drafted P1–P3.                                                                                                                                                                                                                                                                                  |
| 2026-12-06 | VERDICT transcription, PLAN v2 (`fc1f5681`) | Transcribed Aditya's decisions and wrote the v2 text from them.                                                                                                                                                                                                                                 |
| 2026-12-06 | Code and tests                              | Wrote every file in `js4/`, `tests/` and `scripts/`. Tests were committed first (`49d69519`, red); the code followed (`67fd5709`). Four tests were corrected after that, each listed in the commit message and FRICTIONAL.                                                                      |
| 2026-12-06 | Runs                                        | Ran R1, both live runs, the digest, the verifier, the planted copy, the diff, the reappearance list, the premortem, the injection demonstration, fresh-is-not-true, `offline --check`, the clean extraction and the validator.                                                                  |
| 2026-12-06 | Amendment A1 (PLAN §12)                     | Proposed and applied it after the first live run. **Aditya has not reviewed it yet.**                                                                                                                                                                                                           |
| 2026-12-06 | Documents                                   | Wrote README.md, EVIDENCE_MATRIX.md, the PREMORTEM observations, and Claude's FRICTIONAL entries.                                                                                                                                                                                               |
| 2026-12-06 | Final packaging                             | Recorded Aditya's final review and sign-off in VERDICT/PLAN §12/README. Placed his retrospective in FRICTIONAL, adding only checked references. Fixed the PLANTED.md source line. Rebuilt the ZIP and compared paths and hashes with the commit. Re-ran the clean extraction and the validator. |

## What Aditya contributed (only what he has done)

- Ran the review's §5 command himself and sent the output (the three ids and two counts in VERDICT).
- Decided Δ1 (modify, with the event names and the "relisted" rule), Δ2 (accept, with the "not observed in this response" qualification), seeded replay for the two dates, the deterministic digest with an independent verifier, and the network boundary and budgets with zero Claude calls.
- Adopted P1 as his own prediction.
- **Final review (2026-12-06, after the runs):**
  - ran `scripts/personal_checks.sh`, compared F035 and F037 with the raw output, ran the verifier on the clean and the planted digest, and inspected the forced run and the last-writer-wins control;
  - accepted amendment A1, after it had been applied;
  - kept F124 as a documented generator miss;
  - counted K6 and K8 as independent checks within a stated scope;
  - wrote his FRICTIONAL retrospective (entries A–F);
  - signed.

## Other assistance

- Claude Code confirmed which file the verifier opens (the one F037 cites) and corrected the generator of that paragraph (`js4/run.py`). Regenerating changed only that line. No result changed.

## Not included (kept local)

- Aditya's real résumé, contacts and tracker.
- The Claude Code conversation and the screenshot of his terminal.
- The scratch scan scripts, which are outside the repository.
- `.venv/` and caches.
