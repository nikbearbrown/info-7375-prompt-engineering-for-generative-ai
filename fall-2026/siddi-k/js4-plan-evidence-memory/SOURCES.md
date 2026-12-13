# SOURCES

## Started from

- **My JS3** (`../js3-filter-tool-score/`):
  - Copied **unchanged**: the collector, text preparation, location rule, filter, Claude judge port, Claude CLI wrapper and readable-text helper; `filter.v1.1.json`; `judge_v1.md`; the fictional Jordan Lee persona. Checked by sha256: `collect.py`, `filter.py` and `judge.py` are identical to JS3's.
  - **Day 1 is JS3's real live collection** `2026-11-26T02-59-56Z` (975 postings), read from its saved files. Memory v1 refuses to build unless their sha256 matches the one JS3 recorded.
- **My JS1 and JS2:**
  - the `judge_v1` prompt (JS1, byte-identical);
  - the boards, the allow-listed no-redirect fetch, and the rule that a failed board is never "zero postings" (JS2).
- **Public APIs:** `boards-api.greenhouse.io` (Stripe), `api.ashbyhq.com` (Notion), `api.smartrecruiters.com` (Canva). All were probed on 2026-12-06 (read-only GET) to learn how a removed posting looks on each.
- **Claude Code CLI 2.1.330**, model `claude-sonnet-5-5`. **Python 3.13.2** standard library only.

## What Siddi wrote or decided

- **Choices (2026-12-06):**
  - Claude drafts PLAN.md, and Siddi edits it;
  - the reviewer is a fresh, isolated Claude session;
  - the workers are rules vs Claude;
  - the premortem predicts **lost update**.
- **PLAN v1 (`c0e8aaf9`):** Siddi set the budgets (80 requests, 300 s, 200 Claude calls) and the rule that "live" means the board list **and** the per-posting lookup agree, and approved the rest.
- **The review:** Siddi accepted criticisms #1 and #5, named #1 as the counterexample that changed the plan, and judged #2, #3, #4, #7 and #8 "out of scope for one run". Siddi did not accept #6 as a plan change, but chose to run the demos in their own folder anyway.
- **PLAN v2 (`bf1c0211`):** approved at 20:35 ET.
- **Signing the Claude CLI back in** (Siddi's credential; Claude only started the login command in the app's terminal tab).
- **After the run:**
  - FRICTIONAL.md, the driver's-seat reason, a provisional verdict on the two disputed postings, and the sign-off status ("pending"), all saved verbatim.
  - One attribution fix in FRICTIONAL, approved by Siddi; two other suggested corrections declined, so those words stand as written.
  - A go-ahead for the 2-request supplementary Canva lookup.
  - The adjudication of the two disputed postings and the review of the six failed checks, saved verbatim (`labels/ADJUDICATION.md`); the "found but inactive counts as gone" rule (PLAN v3).
  - Signing the README sign-off as drafted (Claude's lines, updated for Siddi's review).

## What Claude contributed

- **The PLAN.md draft and v2 edits.**
- **All code:**
  - `js4/`: store, memory, notes, liveness, checks, run;
  - `tools/`: review, premortem, injection and stale-write demos;
  - `tests/`.
- **The reviewer prompt** (`prompts/review_plan_v1.md`) **and the extraction prompt** (`prompts/extract_v1.md`).
- **The write-ups.**

## Claude's mistakes, found and fixed

- **A false "6 tests pass".** Commit `2a3d2cb8` said "6 tests pass" while the full suite had 1 intermittent error. It was the naive store corrupting the notes file. The record was corrected in `1f312abd`.
- **A wrong sentence in the draft.** The PLAN draft said every edge goes low to high "except S0". That was wrong, and it was fixed before v1 was committed.
- **Two approvals written too early.** The v2 text first said "Siddi approved v2 at about 20:40" before Siddi had approved it. The sentence was removed until Siddi approved, at 20:35; the change-log times were corrected from "~20:40" to 20:35.
- **A sed edit that broke code.** The sed edit in `3bfa8cae` left a syntax error in `tools/review_plan.py`. Fixed in `d6a473f3`.
- **A planted posting that couldn't test anything.** The first planted injection posting was a genuinely relevant job, so a "relevant" verdict could not show the injection worked. It was replaced, before it ran, with an irrelevant one.
- **A miscounted premortem.** The first premortem trial script counted crashed writers as lost updates. Claude kept that output (`evidence/premortem/first-run-*`) and re-ran the trials with separate categories. (Siddi's FRICTIONAL entry says "I kept that evidence and reran"; Siddi chose to keep that wording.)
- **A sample that missed a board.** S4's random sample happened to contain no Canva posting, so the run's evidence lacked the `conflicting` case. This was found after the run and logged in PLAN §8, and shown by a labelled 2-request supplement.
- **Liveness code that overstates disagreement.** The code labels "found but inactive" as `conflicting`, although both sources say the job is not live. Logged in PLAN §8 for Siddi to decide.
- **A wrong statement about a prompt.** A draft of WORKERS.md said Claude's prompt told it to treat the posting as data. That's true only of `extract_v1`, not JS1's `judge_v1`; corrected before commit.
- **Estimated times that were wrong.** Several times in the docs were estimates that the commit and evidence timestamps showed to be wrong ("~20:55", "~21:00", "01:47 UTC"). All were corrected to 20:47, 20:48 and 01:42.
