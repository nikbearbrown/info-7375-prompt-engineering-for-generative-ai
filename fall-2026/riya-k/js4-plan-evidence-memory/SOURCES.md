# SOURCES

## What I started from

| Source | Used for | Date |
|---|---|---|
| **My JS3 agent**, `../js3-filter-tool-score/` (final commit `671d983`) | `js3/text.py` copied unchanged to `js4/text.py`; the location states of filter v1.1 (`location_state` in `js4/claims.py`); the fictional persona `persona/arya-sahni.json` | 2026-11-30 |
| **My JS2 agent**, `../js2-loop-tools-diff/` (final commit `6a800a2`) | `jsagent/ats.py` → `js4/ats.py` (adapted: PLAN §6 URLs, `includeCompensation`, extra fields); `jsagent/policy.py` → `js4/policy.py` (SmartRecruiters dropped; state-write helpers removed); the shape of the loop (budgets, retries, exits); **Day 0 = its saved 2026-11-10 19:45 UTC bodies, replayed (SEEDED), read in place** | 2026-11-30 |
| Greenhouse Job Board API, Ashby posting API (public, read-only, no login) | board lists and per-posting lookups, from the allow-list in `js4/policy.py` | live 2026-11-30 |
| Python 3.13.7 standard library; Claude Code CLI 2.1.332 | everything | |

No Lectern or Reallocation Engine code. I did not read or use any classmate's JS4 folder.

## What I did (Riya)

- **The four design choices PLAN v1.0 was built on** (chat, 2026-11-30): build on JS3 + the JS2 boards; Day 0
  seeded + two live days; Greenhouse vs Ashby as the two workers; lost update as the premortem prediction.
- **The review verdicts** (accept / partly / which counterexample) and the budgets, after reading the fact checks
  (`PLAN.md` §9).
- **The two later amendments** A1 and A2 (`PLAN.md` §11), after reading F1 and F2.
- **The independence call** (`WORKERS.md`).
- **Day 2's live run** (pending), FRICTIONAL.md, and the sign-off.

## What Claude contributed

**Claude Code (Claude Opus 5.5), main session, 2026-11-30:**

- Wrote the wording of PLAN.md (v1.0, v1.1, v1.2), EVIDENCE.md, PREMORTEM.md (§1–§2 before any code), and the other
  documents in this folder, from my choices. It proposed the default budgets, which I confirmed.
- **All JS4 code and all tests** (`js4/`, `tools/`, `tests/`). The v1.2 tests (`tests/test_v12.py`) were written
  before the v1.2 code and logged failing (`tests/logs/03-*`). The other tests were written alongside the code.
- Ran Day 0 (SEEDED), Day 1 (live), the planted checks, the premortem trigger, the injection demo and the recheck in
  my session.
- Fact-checked the review's findings #11, #12, #14 and #15 against JS2's files (`review/fact-checks.txt`).
- **Errors Claude made and caught in this session:** a pay quote kept a trailing space (test failed, fixed before any
  run); the premortem trigger script crashed on a closure bug in its first run (fixed, rerun; `PREMORTEM.md` §3); the
  injection comparison first counted run-specific file paths as differences (fixed); FINDINGS F7 first said Ashby sent
  no pay fields at all, when OpenAI sends 680 (corrected before commit).

**Claude as reviewer:** `review/claude-review-1.json` is a fresh headless `claude -p` session (`claude-opus-5-5`,
2026-11-30 19:57 UTC, $0.38). It was given only `review/review-prompt.md` (instructions + PLAN v1.0) and returned
21 findings, saved as received. It tried to read the JS2 folder and the permission was denied, so it flagged its Day 0
points as unchecked. I did not use its wording in PLAN v1.1 without checking the finding (§9).

**Probes before the run (disclosed):** Claude Code sent 2 GETs to
`api.ashbyhq.com/posting-api/job-board/notion?includeCompensation=true` on 2026-11-30 around 20:00 UTC, outside the
agent, to see the compensation field's shape. The first got HTTP 403 (no User-Agent); the second returned 176
postings with empty compensation. Not part of any recorded run.

**Development runs (disclosed):** before the recorded Day 0, Claude Code ran a Day 0 replay once in a scratch folder
outside this repo, to smoke-test the code. It was deleted; only the recorded runs in `runs/` count.
