# SOURCES

## What I used
- **My Job-Search Agent 3:** carried into `agent4/`: `policy.py`, `fetch.py`, `providers.py`, `loop.py`, `resume.py` (from JS2 via JS3); `filter.py` (FILTER.md v1.2); `claude.py`, `judge.py` (from JS1 via JS3); `scripts/recompute_filter.py`; the persona `data/resume_jack_spencer.json`. Also JS3's saved 2026-11-10 and 2026-11-24 board responses and run records (`out/evidence/`, `out/runs/`), which S-1 turned into memory v1.
- **Public job-board APIs** (read-only): Greenhouse `figma`, Lever `spotify`, Ashby `snowflake`, the deliberately missing Greenhouse board `no-such-board-js2`, and the Greenhouse and Lever per-posting endpoints.
- **Claude Code CLI 2.1.316** with `claude-opus-5-5`: as the plan's first reviewer, and as the agent's S5 reader and S7 summary writer.
- **Claude Code in VS Code** (`claude-opus-5-5`) as my coding assistant, 2026-12-06.
- **Python 3.12.10** standard library.

## What I wrote or decided
- Approving PLAN.md v1 (sections 1–6 as drafted); choosing the reviewer (a fresh Claude session), the two workers (two boards, same scorer) and the premortem (lost update).
- Verifying each of the reviewer's eight criticisms (C1, C2, C3, C5, C6 on the first pass; C4, C7, C8 on a second), naming C1 as the counterexample that changed the plan, approving PLAN.md v2 and its one budget change (Claude sessions 30 → 31).
- Reopening R1 and R2 after the day-2 run, and choosing to fix both.
- The "My view" lines, my reflections in FRICTIONAL.md, and the signature on the sign-off.

## What Claude Code contributed
- **All code** in `agent4/` (new: `store.py`, `memory.py`, `diff.py`, `liveness.py`, `evidence.py`, `notes.py`, `worker.py`, `coordinator.py`), `scripts/`, `experiments/` and `tests/`, including the wrong versions in `tests/wrong_versions.py`.
- **The pre-plan probes** and the facts in PLAN.md section 0 (including the Greenhouse pay miss, corrected in section 10).
- **The proposals and wording** of PLAN.md v1, v2 and the section 10 entries; the review harness (`review/reviewer_system_prompt.md`) and its read of each criticism.
- **The prompts** `prompts/claims_v1.md` and `prompts/summary_v1.md`.
- **Running** every probe, the bootstrap, the day-2 run, and every experiment.
- **Drafts** of README.md (including the sign-off wording and the driver's-seat "why" column), EVIDENCE_MATRIX.md, TWO_WORKERS.md, the memory report, this file, and the factual log in FRICTIONAL.md.

## What Claude did not contribute
- Any posting or result. Every posting is from a saved board response. The injected posting, the test postings and the planted summary are labeled CONSTRUCTED or PLANTED.
- The decisions listed under "What I wrote or decided", the "My view" lines, and the signature.
