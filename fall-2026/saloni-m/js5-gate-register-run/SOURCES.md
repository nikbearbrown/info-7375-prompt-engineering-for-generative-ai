# SOURCES — what came from where

## My earlier work (reused)

| JS5 file | from | change |
|---|---|---|
| `js5/boards.py`, `js5/filter.py`, `js5/checks.py`, `js5/text.py`, `js5/claude.py` | `../js4-plan-evidence-memory/js4/` (themselves from JS3) | package name only |
| `js5/fetch.py` | JS4 | package name and User-Agent |
| `js5/policy.py` | JS4 (JS2's policy) | one addition: a per-host path rule for `jobs.ashbyhq.com` |
| `FILTER.md` | JS4 (JS3 v1.0) | unchanged |
| evaluation set, hand-labelled part | my 87 JS3 hand labels (`../js3-filter-tool-score/labels/`, 2026-11-26) and JS3's saved raw responses | joined by `scripts/build_eval_set.py` |
| evaluation set, dead part | JS4 memory `out/state/seen.json` v10 (gone on 2026-12-09) | re-checked live 2026-12-13 |
| persona | JS1 (`personas/priya-nair.resume.json`, from the Reallocation Engine's example persona) | location and authorization added for JS5 in `config/eligibility.json` |

Not used: Madison, Reallocation Engine code. No outreach drafts were written.

## Claude

**Claude Code** (desktop app, model Claude Opus 5.5), 2026-12-13, in one session: found my JS1–JS4
folders; wrote APPROVAL.md v1.0, all new `js5/` modules, `tests/test_js5.py` (after the code, not
before), the scripts, the SYNTHETIC adversarial cases, the configs, and drafts of REGISTER.md,
CONTROLLED-FAILURE.md §0, CLAIMS.md, the ten packet documents, SIGNOFF.md (facts only) and this file;
ran the tests, the evaluation, the two live proposal runs, the fingerprint demo and the wrong-version
check; found the two defects of the first live run on its review sheet and fixed them (APPROVAL §10).

**Claude via `claude -p`** (`claude-sonnet-5-5`; the CLI's usage report also lists
`claude-haiku-4-5-20251001`), no tools, empty temp dir:

| when (UTC) | what | saved |
|---|---|---|
| 2026-12-13 15:18:21 | draft status report from the run records (`prompts/draft_report_v1.md`) | `out/claims/claude-draft-report-20261213T151821Z.json` |
| (pending) | packet review (`prompts/review_packet_v1.md`) | `review/claude-review-*.json` |

SALONI-WRITES: one or two lines: what you accepted, changed or rejected from Claude's work in JS5 (for
example a default you changed in APPROVAL §8, a finding you rejected in the audit note).

## Course material

Chapters 13–15 of the course book (`../../../chapters/13-…`, `14-…`, `15-supervised-capstone.md`):
the approval predicate, the register questions, the ten packet names, the casebook fields, the Gap
Account, the sign-off template. The packet validator in `js5/packet_check.py` is my own implementation
of the three conditions Chapter 15 describes (containment, presence, a 40-character floor).

## External

Greenhouse Job Board API and Ashby Posting API (public, unauthenticated GETs); Ashby public job pages
(robots.txt checked 2026-12-13: `/api/`, `/b/`, `/meeting/` disallowed, job pages not).
