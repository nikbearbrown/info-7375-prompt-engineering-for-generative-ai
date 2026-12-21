# Sources

Where the code, data and text in this folder came from, and under what terms. Drafted by Claude on
2026-12-20. Who did what is in [docs/DRIVERS-SEAT.md](docs/DRIVERS-SEAT.md).

## Code

| Part | Origin | License / terms |
|---|---|---|
| `agent/common/`, `agent/boards/`, `agent/claude/`, parts of `agent/gate.py` | copied from Isaac's earlier assignments JS1–JS5 in the working repo (`77b5a01`), written with Claude; each file's header says so | course work, no open-source license given |
| All other code, tests, scripts | written by Claude (Claude Code, Opus) from Isaac's decisions, 2026-12-19 to 2026-12-20 | course work, no open-source license given |
| Python standard library | Python 3.11 | PSF License |
| pytest 8.4.2 | PyPI | MIT (package metadata) |
| anthropic 2.3.0 (optional API line) | PyPI | Apache-2.0 (package metadata) |
| Claude Code (`claude -p`) | Anthropic; not included in this folder | Anthropic's terms for Claude Code |

## Data

| Data | Origin | Terms |
|---|---|---|
| Job postings (Stripe, Cloudflare, OpenAI), captured 2026-12-19 | public Greenhouse and Ashby job-board APIs | the companies' published postings; API terms in [docs/02-data-boundary.md](docs/02-data-boundary.md). Kept only as evaluation evidence |
| Hand labels | Isaac | course work |
| Persona Aarav Patel | invented for the course (JS1) | synthetic |
| SEEDED postings and failure cases | written by Claude | synthetic |
| Lookup tables in `data/` | drafted by Claude, reviewed by Isaac | course work |

## Model output

Extractions, evaluation replies and the audit review are Claude output (models
`claude-sonnet-5-5` and `claude-opus-5-5`), saved as returned in `runs/`, `failure/evidence/`
and `audit/`.

## Text

`GATE.md`, `EVAL_REPORT.md`, `failure/*.md` and `docs/*.md` were drafted by Claude. Sections
marked "(Isaac)" are written by Isaac only. The course brief is not included (course material).
