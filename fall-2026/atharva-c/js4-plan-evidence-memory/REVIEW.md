# REVIEW.md — review of PLAN.md v1.0

- **Reviewer:** Claude, as a first reviewer: a fresh subagent (Opus 5.5) with no access to the drafting reasoning. Its full report is in `review/claude-review-2026-11-29.md`, verbatim, with the prompt.
- **Reviewed:** commit `3586d97` (PLAN.md v1.0 + plan.json v1.0).
- **Not reviewed by a person yet.** No classmate or TA has reviewed this plan. The table below was checked by Claude (the drafting session) against the committed code. **I (Atharva) still have to confirm the "Checked how" column myself before signing off** (see `SIGNOFF.md`).

## Timing note (honesty)

Two files were written **after** v1.0 was committed and **while** the review was running: `agent/memory.py` and `agent/liveness.py`. Both already did what review items #5 (API URLs, 404/unknown rules) and #11 (history file first, then atomic rename) ask for. The plan text did not say any of this, so the review was right that v1.0 *as written* allowed the failure. The v1.1 text now says it. I don't claim the plan anticipated these points.

## Each criticism: checked how, and what I did

| # | Criticism (short) | Checked how | True? | Decision |
| :--- | :--- | :--- | :--- | :--- |
| 1 | A failed board → all its remembered postings recorded as gone | Read v1.0 §2 S4 + §4 S4→S9: S4 uses today's uids with no board scope, and `not_listed ⊆ remembered` holds when a whole board is missing. `loop.py` line 147: skipped boards get status `skipped`; line 230: `flagged`, neither of which is in v1.0's `ok|failed` set | yes | **Accepted. This is the counterexample that changed the plan:** S4 is now scoped per `ok` board, and other boards go to `unobserved` |
| 2 | Facts behind failed claims still go into memory | v1.0 §5 row 5: "memory is still written" with no marking | yes | **Modified:** kept writing memory (the observation happened), but those facts are marked `verified: false` instead of dropped |
| 3 | Two different "new" counts | `loop.py` 232–237 computes `new` when `seen` is given; 299–328 reads and writes `out/seen.json`. `seed/.../report.json` really says `new` = 162/218/20 (all of them) | yes | **Accepted:** S2 runs with `seen=None`; S8 gets memory as an input |
| 4 | Seeded facts get the run's date | v1.0 §7 doesn't say where `observed_at` comes from | yes (as an ambiguity) | **Accepted:** capture time + `seeded: true` |
| 5 | Liveness on stored URLs breaks the allow-list | `loop.py` 66/78 store `absolute_url`/`hostedUrl`; seed URLs are on `job-boards.greenhouse.io` / `jobs.lever.co`, which are not in `ALLOWED_HOSTS` | yes for the v1.0 text | **Accepted.** `agent/liveness.py` (written during the review) already built API URLs; the plan now says so |
| 6 | Steps can't run: policy blocks `state/`/`notes/`; S3/S4/S8 write without permission; Day 1 has no liveness | `git show 3586d97:.../agent/policy.py` line 87: `outside out/` → blocked | yes | **Accepted:** policy extended and tested before any run; permissions fixed; Day 1 writes a `skipped: seeded` liveness file |
| 7 | Shared 60 s budget starves S5; `max_liveness_requests` key missing | `budget.json` has no liveness key (grep count 0) | yes | **Accepted:** separate S5 time budget; keys added |
| 8 | Stale-write handling contradicts itself | v1.0 §5 table says exit; the paragraph below says re-read and write again | yes | **Accepted for memory (exit, no retry). Modified for notes:** a worker rebuilds only its own entries once (explained in v1.1 change 6) |
| 9 | Tautological edge checks | Raw-file count and request events are appended in the same `_visit` call; parsed count and report count both come from `extract_jobs` | yes | **Accepted:** replaced with checks that compare different code paths (`postings.load_run` vs `extract_jobs`, a direct `len(jobs)`), set equalities, and a pointer that must resolve. The remaining weakness: both sides still read the same raw bytes, so they cannot catch a wrong response from the server |
| 10 | Which raw file S3 parses after a retry | `postings.load_run` skips `status != 200` | partly (already safe in code) | **Accepted as a written rule** |
| 11 | Crash in S9 blocks later runs; stale lock | `memory.py` (during review) writes history first, then `os.replace` | partly | **Modified:** no automatic repair. S1 stops with `memory-inconsistent` and I fix it by hand |
| 12 | plan.json and PLAN.md disagree on edges | `python3 -m agent.plan_check` on v1.0 printed 21 derived edges vs 17 in the prose. I found this before the review returned, and the review found it too | yes | **Accepted:** edges derived from plan.json (27 in v1.1), and every one has a condition |
| 13 | Budget owner unclear | `budget.json` `_note` names JS2's GATE.md | yes | **Accepted:** PLAN.md controls; only I pass `--approve`; `max_claude_calls` enforced |

## Rejected

Nothing was rejected outright. Two items were changed instead of taken as given (#2, #11), and one was taken only in part (#8, for notes).
