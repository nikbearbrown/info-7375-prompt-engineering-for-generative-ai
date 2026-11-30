# Frictional

*Provenance: Claude (Opus 5.5) drafted the entry below on 2026-11-30 from the session record (commands run, outputs, commits). It is in first person for me to review, correct and rewrite. Anything I did not do myself is marked "Claude". The "In my own words" section is mine to write.*

## Nov 29–30, 2026 (one evening session, ET) — plan, review, build, two runs

- **What happened:** I gave Claude the JS4 assignment in the Claude Code desktop app. It moved the session into my INFO7375 repo, read my JS3 code, and created branch `js4-plan-evidence-memory`. Before writing any JS4 code, it copied the JS3 modules and the Nov 23 seed, then wrote `PLAN.md` v1.0 and `plan.json` and committed them alone (`3586d97`).
- **Review (Claude as first reviewer):** a fresh subagent with no access to the drafting reasoning returned 13 findings (`review/claude-review-2026-11-29.md`, verbatim). Claude checked each against the committed code, for example `git show 3586d97:…/policy.py` showing `state/` writes were blocked, and the seed's `report.json` really saying `new: 162/218/20`. All 13 held up. **The one that changed the plan most:** a board that fails on Day 2 would have made the agent remember all ~218 of its postings as gone, and every v1.0 edge check would still have passed. v1.1 scopes the diff per `ok` board (`8f69606`). I took two findings in modified form (#2: keep failed facts as `verified: false` instead of dropping them; #11: stop and report instead of auto-repair) and one only in part (#8, the notes retry).
- **Friction 1 — the plan and its JSON disagreed:** `agent/plan_check.py` derived 21 edges from `plan.json` v1.0, while PLAN.md's prose listed 17. Claude's own checker found this before the review returned; the review found it too (#12). v1.1 derives edges from `plan.json` (27) and gives every one a condition. `edges.uncovered()` refuses to run if any lacks one.
- **Friction 2 — timing honesty:** `memory.py` and `liveness.py` were written while the review was running, and they already handled two review points (#5, #11). The plan text did not say so. `REVIEW.md` says this instead of claiming the plan foresaw it.
- **Friction 3 — run-id collision, caught by an edge check:** the first end-to-end test replayed the seed twice. Both runs got id `day1-seeded-…`, and the S6 notes edge check failed with `worker-A has 2 accepted writes`. Run ids now include the time, and a run refuses to reuse a folder (`1efc79b`, PLAN v1.2 #1).
- **Friction 4 — unplanned live requests:** the deliberate stale-write rerun replayed Day 2's board lists, but because only *seeded* replays skipped S5, it made 20 **live** liveness GETs at 04:43 UTC. They were allow-listed and within budget, but not planned. Fixed so every replay skips S5 (`6f87cda`) and logged in PLAN v1.2 #2.
- **Friction 5 — the Claude summary-writer test failed:** `claude -p` returned `Failed to authenticate: OAuth session expired`. The budget allowed 1 call, so it was skipped, not retried (PLAN §5). `agent/claude_summary.py` and the failed response are committed. Rerunning it is my decision, because it needs a budget reset.
- **Findings I did not expect:**
  - **Workers are not independent.** All 4 of A's errors on my 90 labels are also B errors (about 0.7 expected if independent).
  - **Injection.** The planted posting's instructions were stored as plain text and not followed, but both workers *kept* it, because its words match the rules.
  - **Two stores, no joint commit.** The rejected rerun's worker notes were still accepted into `notes.json`.
- **What ran:** Day 1 seeded (116/116 claims pass, memory v1), premortem (lost update shown without the version check, prevented with it), Day 2 live (399 postings, 22 new, 23 not listed, 5 of 20 liveness checks 404), stale write rejected, 5 planted errors all caught, and 1 known gap (a sponsorship misreading with a real quote) that passes.
- **Tests:** 50 pass. Tests-first: `bacab72` → `874f287` (memory) and `12b1f6d` → `b0d3239` (diff/edges/claims/verify/notes). Written after the code: `tests/test_liveness_scorers_plan.py`, `tests/test_run.py`.
- **Unresolved:**
  - No human reviewer of the plan.
  - The four new budget keys await my acceptance.
  - Sponsorship checks verify quotes, not their meaning.
  - A 200 from the posting API is not proof the application is open.
  - 18 dropped postings were not liveness-checked.
  - Notes and memory are not committed together.
  - Nothing has been pushed (this repo has no remote configured).
- **Reference commits:** `3586d97` plan v1.0 · `8f69606` v1.1 after review · `bacab72`/`874f287` memory tests → code · `12b1f6d`/`b0d3239` run-logic tests → code · `1efc79b` run.py + premortem prediction · `21ac964` Day 1 · `c6cdb4e` premortem results · `0525e5a` Day 2 · `6f87cda` stale write, planted errors, diff, independence.

## Accepted / modified / rejected from Claude (to confirm)

- **Accepted:** the plan structure; S4 scoped per board (from the review); compare-and-swap with history files; liveness from the posting API, with `unknown` never meaning `gone`; the planted-error design.
- **Modified:** review #2, #8 and #11 (see `REVIEW.md`).
- **Rejected:** nothing yet. *(My review may change this.)*

## In my own words

*(Atharva writes this section: what I checked myself, what I changed, what I learned, what is still open.)*
