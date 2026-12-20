# SOURCES.md

## Starting point
- My JS3 agent, commit `5dbeea1` (built on my JS2 and JS1). The fictional persona Priya Nair is from the course's Reallocation Engine repo.
- Inherited from JS3: `agent/`, `js3/`, `mcp/`, tests (259), labels, `GATE.md` (JS2), and the Nov 10 frozen snapshots with `CORPUS.sha256`.

## Data
- Scale AI's public Greenhouse job board API (`boards-api.greenhouse.io`), the only allow-listed host. Read-only. No login, no applications.

## AI contributions
- **Claude (claude.ai chat, Opus 5.5)**: planned the steps; drafted PLAN.md v1 and v2 from my decisions; drafted PREMORTEM.md; wrote the terminal commands, the Claude Code build prompt, and drafts of EVIDENCE.md, SIGNOFF.md, README.md and FRICTIONAL.md, including the three reflection lines in FRICTIONAL.md, which I checked against my own thinking. I reviewed and edited them; the decisions, the verdicts on the review, and the signature are mine.
- **Claude (a separate claude.ai chat, Opus 5.5, 2026-12-06)**: first reviewer of PLAN.md v1 (`reviews/plan-review-claude-2026-12-06.md`). I checked each criticism myself (PLAN.md section 6).
- **Claude Code 2.1.332 (Opus 5.5, Northeastern Enterprise seat)**: wrote all of `js4/`, the JS4 tests, `config/js4_budgets.json` and `config/injection_patterns.json`, following my prompt and decisions. Part of stages 4–7 ran in auto mode, and one edit to `js4/checks.py` was made by a Bash script without my approval; I reviewed that edit with `git diff` (SIGNOFF.md). I approved, ran and committed everything else.
- **Claude via `claude -p`, inside the agent**: Worker B's judgments and the summary in the LIVE run (11 calls, 2026-12-06). Its outputs are data that my checks verified, not instructions.
- Other AI tools: None.

## Software
- Python 3.14.10 standard library only; uv for the virtual environment; git; jq and curl for my independent checks.
