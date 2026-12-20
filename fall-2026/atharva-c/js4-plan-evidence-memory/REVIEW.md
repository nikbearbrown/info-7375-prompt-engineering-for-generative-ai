# REVIEW.md — Review of PLAN.md v1.0

- **Reviewer:** Claude (Opus 5.5) as a fresh subagent with no access to the drafting reasoning. The full verbatim report and prompt are saved in `review/claude-review-2026-11-29.md`.
- **Reviewed artifact:** Commit `3586d97` (`PLAN.md` v1.0 + `plan.json` v1.0).
- **Verification status:** No classmate or TA reviewed this plan. Claude checked all 13 findings against the committed code during drafting. On 2026-11-30 I re-ran the checks for rows 1, 6, 7 and 12 myself (`grep` on `agent/loop.py`; `git show 3586d97:` on `policy.py` and `budget.json`; `agent.plan_check` on the v1.0 `plan.json`), and all four matched. Rows 2–5, 8–11 and 13 rely on Claude's check.

## Timing Note

Two modules (`agent/memory.py` and `agent/liveness.py`) were written after `v1.0` was committed (`3586d97`) while the subagent review was running. Both already implemented what review items #5 (API URLs, `404`/unknown rules) and #11 (history file first, then atomic rename) asked for, even though the `v1.0` plan text did not specify them. The review was right that `v1.0` as written permitted those failures; `v1.1` (`8f69606`) updated the plan text to match, without claiming `v1.0` anticipated them.

## Findings Checked Against Code

| # | Criticism (short) | Checked how (rows 1, 6, 7, 12 confirmed by me) | True? | Decision |
|---|---|---|---|---|
| 1 | A failed board records all its remembered postings as gone | `PLAN.md` v1.0 §2 S4 + §4 S4→S9 (no board scope on `not_listed ⊆ remembered`); `agent/loop.py` line 147 (`skipped` status) and line 230 (`flagged`), neither in `v1.0`'s `ok/failed` set | yes | **Accepted:** `v1.1` (`8f69606`) scopes the diff per `ok` board so failed/skipped boards are treated as unobserved, not gone |
| 2 | Facts behind failed claims still go into memory | `PLAN.md` v1.0 §5 row 5 ("memory is still written" with no status flag) | yes | **Modified:** Kept writing memory because the observation occurred, but marked those facts `verified: false` instead of dropping them |
| 3 | Two different "new" counts | `agent/loop.py` lines 232–237 (`seen` passed) vs. lines 299–328 (`out/seen.json`); `seed/.../report.json` lists `new: 162/218/20` | yes | **Accepted:** S2 runs with `seen=None`; S8 takes memory as input |
| 4 | Seeded facts get the run's date | `PLAN.md` v1.0 §7 omits `observed_at` provenance for replays | yes (ambiguity) | **Accepted:** Store original capture time plus `seeded: true` |
| 5 | Liveness on stored URLs breaks the allow-list | `agent/loop.py` lines 66/78 store `absolute_url`/`hostedUrl` (`job-boards.greenhouse.io` / `jobs.lever.co`, outside `ALLOWED_HOSTS`) | yes (for `v1.0` text) | **Accepted:** `agent/liveness.py` constructs API URLs on allow-listed hosts; `v1.1` documents this rule |
| 6 | Steps cannot run (`policy.py` blocks `state/` and `notes/`; missing permissions; no Day 1 liveness) | `git show 3586d97:.../agent/policy.py` line 87 blocks writes outside `out/` | yes | **Accepted:** Extended and tested `policy.py` before any run; fixed step write permissions; Day 1 writes a `skipped: seeded` liveness file |
| 7 | Shared 60 s budget starves S5; `max_liveness_requests` key missing | `budget.json` had no liveness request cap key (grep count 0) | yes | **Accepted:** Added separate S5 time budget and `max_liveness_requests` cap |
| 8 | Stale-write handling contradicts itself | `PLAN.md` v1.0 §5 table says exit, while the paragraph below says re-read and write again | yes | **Accepted** for memory (exit, no retry). **Modified** for notes: a worker rebuilds only its own entries once (`v1.1` change 6) |
| 9 | Tautological edge checks | Raw-file count and request events appended in the same `_visit` call; parsed and report counts both came from `extract_jobs` | yes | **Accepted:** Replaced with cross-path checks (`postings.load_run` vs. `extract_jobs`, direct `len(jobs)`, set equalities, and resolvable pointers), noting both still read the same raw response bytes |
| 10 | Which raw file S3 parses after a retry | `postings.load_run` skips `status != 200` | partly (safe in code) | **Accepted** as an explicit written rule in `v1.1` |
| 11 | Crash in S9 blocks later runs; stale lock | `agent/memory.py` writes history file first, then `os.replace` | partly | **Modified:** Rejected automatic repair; S1 halts with `memory-inconsistent` for manual recovery |
| 12 | `plan.json` and `PLAN.md` disagree on edges | `python3 -m agent.plan_check` on `v1.0` derived 21 edges vs. 17 in prose | yes | **Accepted:** Derive all 27 edges from `plan.json` in `v1.1` and require a condition on every edge |
| 13 | Budget owner unclear | `budget.json` `_note` still referenced JS2's `GATE.md` | yes | **Accepted:** `PLAN.md` governs budgets; only Atharva passes `--approve`; `max_claude_calls` enforced |

## Budget Keys Decision (`budget.json`)

I accepted all four keys on 2026-11-30. Values are from `budget.json`; the reasons cite what the Day 2 run actually did.

- **`max_liveness_requests` (`20`):** Accepted. All 20 were used (15 shortlist postings plus 5 of the 23 dropped ones), so 18 dropped postings went unchecked. That cost is recorded in SIGNOFF "Not checked" #3; for this assignment, I prefer a small, polite number of requests over full coverage.
- **`max_liveness_seconds` (`30`):** Accepted. The 20 Day 2 checks took about 12 s, well under the limit. It keeps S5 separate from S2's 60 s budget (review #7).
- **`liveness_pause_seconds` (`0.5`):** Accepted. It spaces requests to a public API, and there were no errors or rate limits on Day 2.
- **`max_claude_calls` (`1`):** Accepted. The one call was used up by the auth failure and was skipped, not retried, as the plan says. I am not raising it for this submission.

## Summary of Decisions

- **Accepted:** 10 items directly (#1, #3, #4, #5, #6, #7, #9, #10, #12, #13).
- **Modified:** 3 items (#2 keep unverified facts with `verified: false`; #8 exit on memory conflict, rebuild own entries once for notes; #11 halt on inconsistency instead of auto-repair).
- **Rejected:** none. None of the 13 review findings were rejected outright, and all 4 proposed budget keys were accepted.
