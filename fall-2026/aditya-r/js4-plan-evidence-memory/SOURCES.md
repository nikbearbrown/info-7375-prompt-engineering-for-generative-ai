# SOURCES — Job-Search Agent 4

_Kept up to date during the work. Aditya's own contributions are listed only once he has made them._

## Starting point

| Source | Revision | Used for | How |
|---|---|---|---|
| My JS3, `fall-2026/aditya-r/js3-filter-tool-score/` | `a87097d` (tree `46d8511f…`, identical at `origin/main` `10292a07`) | captures, `CAPTURES.json`, `inherited/{rules,board,providers}.py`, persona; the shortlist only to choose the running example | planned copy at PLAN step P1, hashes checked (PLAN E3). Not yet copied |
| My JS2, `fall-2026/aditya-r/js2-loop-tools-diff/` | `a87097d` (tree `e15a54ed…`) | `agent/net.py`, `agent/policy.py`; exit codes and retry policy (GATE.md §4) | planned copy at P1. Not yet copied |
| The Reallocation Engine, `nikbearbrown/the-reallocation-engine` | `522711db` (upstream main, fetched 2026-12-06); file `scripts/ats/liveness-core.mjs`, last changed `d08afdd` | the idea of three liveness outcomes (expired / active / uncertain) and "HTTP 404/410 on the posting means expired" | **idea only, no code copied** (that file is JavaScript and classifies rendered pages) |
| Lectern | — | not used | — |

## Course documents read (2026-12-06)

- The JS4 brief: the Canvas page saved as a PDF, 4 pages, printed 2026-12-06.
- `prerequisites/ai-policy.md`, `frictional.md`, `github-submission.md` and `relative-quartile.md` at `origin/main` `10292a07`. These four files are unchanged since `7e5c3d0`, the revision JS3 read.

## What Claude (Claude Code, Opus 5.5, `claude-opus-5-5`) contributed

| Date | Part | Claude Code did |
|---|---|---|
| 2026-12-06 | Inspection | Located my JS1–JS3 work. Created the worktree and branch. Recomputed the capture and inherited-file hashes. Wrote read-only scans of the saved captures (they are not part of the submission). These found S50's `isRemote`/`workplaceType` conflict, the "sponsor" false friends, and the Amsterdam `6866549002` case. |
| 2026-12-06 | PLAN.md v1 (`f5a8711d`) | Drafted the whole plan at Aditya's request. |
| 2026-12-06 | First review | A separate Claude Code subagent reviewed the committed v1. It was given only the plan, the brief and the source files, not the drafting session's notes. Claude Code (the main session) then checked each criticism against the files. See `review/`. |
| 2026-12-06 | PREMORTEM.md | Drafted the predictions. Aditya has not yet confirmed them. |

## Not included (kept local)

- Aditya's real résumé, contacts and tracker, and the Claude Code conversation itself.
- The scratch scan scripts, which are outside the repository.
