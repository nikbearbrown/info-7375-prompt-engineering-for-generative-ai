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

**Claude Code** (desktop app, model Claude Opus 5.5), one session on 2026-12-13 ET, commits
`7e87c7f1` to `de139613`. Every commit was made by Claude Code with the trailer "Co-Authored-By:
Claude Opus 5.5". Evening times are ET on 12-13; the records from that evening are stamped 12-14 UTC
(ET + 5 h).

- **Morning (commits at 10:06–10:28 ET, 15:06–15:28 UTC on 12-13: `7e87c7f1`, `a829d477`, `88a1fe1d`):** found my
  JS1–JS4 folders; wrote APPROVAL.md v1.0, all new `js5/` modules, `tests/test_js5.py` (after the code,
  not before), the scripts, the SYNTHETIC adversarial cases, the configs, and drafts of REGISTER.md,
  CONTROLLED-FAILURE.md §0, CLAIMS.md, the ten packet documents, SIGNOFF.md (facts only) and this file;
  ran the tests, the evaluation, the two live proposal runs, the fingerprint demo and the wrong-version
  check; found the two defects of the first live run on its review sheet and fixed them (APPROVAL §10
  G1–G3).
- **Evening, from 7:32 pm ET (records from 2026-12-14 00:32 UTC):** I typed every `js5.gate decide`
  command. Claude Code ran the re-proposals, including one with a misspelled `--exclude` uid (00:34 UTC,
  unused); implemented `--only` (APPROVAL §10 G4; `d197071a`, 7:52 pm ET); committed my approval and my
  controlled-failure prediction (`183f5348`, 7:57 pm ET), then ran the pre-trigger verify and triggered
  the controlled failure (00:57 UTC); fixed a git-lookup bug in two scripts (`fdbac2fa`); ran the
  recovery proposal and, after my approval, the export with A9 (01:03 UTC; `cf9ec50b`, 8:05 pm ET); ran
  the packet review after my predictions commit (01:08 UTC; `232ade4d`); carried out the audit
  remediation from my judgments, including saving `jobs.ashbyhq.com/robots.txt` and re-running the
  wrong-version check (`7b2688b1`, 8:24 pm ET); and, at my request, made the gate refuse an approval of
  a refused proposal, with regression tests (APPROVAL §10 G7; `de139613`, 8:36 pm ET, 01:36 UTC).

**Claude via `claude -p`** (`claude-sonnet-5-5`; the CLI's usage report also lists
`claude-haiku-4-5-20251001`), no tools, empty temp dir:

| when (UTC) | what | saved |
|---|---|---|
| 2026-12-13 15:18:21 | draft status report from the run records (`prompts/draft_report_v1.md`) | `out/claims/claude-draft-report-20261213T151821Z.json` |
| 2026-12-14 01:08:19 | packet review (`prompts/review_packet_v1.md`), after the predictions commit `3dde4497` | `review/claude-review-20261214T010958Z.json` |

I used Claude Code to inspect, implement, test, and document changes to JS5, but I reviewed the resulting evidence and made the owner decisions myself. I kept all six APPROVAL §8 defaults, assessed the 12 audit findings (9 revise and 3 acknowledge), and narrowed the agent's intended use as described in Part B. A Claude chat also helped me review the job postings; I considered that assistance when making my own approval and refusal decisions.

## Course material

Chapters 13–15 of the course book (`../../../chapters/13-…`, `14-…`, `15-supervised-capstone.md`):
the approval predicate, the register questions, the ten packet names, the casebook fields, the Gap
Account, the sign-off template. The packet validator in `js5/packet_check.py` is my own implementation
of the three conditions Chapter 15 describes (containment, presence, a 40-character floor).

## External

Greenhouse Job Board API and Ashby Posting API (public, unauthenticated GETs); Ashby public job pages
(robots.txt checked 2026-12-13: `/api/`, `/b/`, `/meeting/` disallowed, job pages not).
