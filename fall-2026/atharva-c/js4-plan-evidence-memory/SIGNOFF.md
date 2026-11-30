# Sign-off — Job-Search Agent 4

*Drafted by Claude (Opus 5.5) on 2026-11-30. Every "How" entry is written as it actually happened in the session. **Not signed:** I (Atharva) sign or withhold below only after doing the "Before I sign" items myself.*

## Checked: which properties, by which of my own tests

| Property | Test / evidence |
| :--- | :--- |
| Plan written and committed before any JS4 code or run | `git log`: `3586d97` (PLAN v1.0) precedes all agent code and every run |
| Plan is acyclic **and** executable in the listed order | `python3 -m agent.plan_check`; `tests/test_liveness_scorers_plan.py::PlanCheck` (including `test_acyclic_but_not_executable_in_listed_order`) |
| Every derived edge has a condition | `tests/test_run_logic.py::EdgeCoverage::test_every_derived_edge_has_a_condition` |
| Failed board ≠ gone (the review counterexample) | `test_run_logic.py::DiffScoping::test_failed_board_is_unobserved_not_gone`, `::test_v1_0_style_diff_is_caught_by_the_edge_check`; `test_run.py::test_day2_failed_board_is_not_gone` |
| Stale write rejected | `test_memory.py::CompareAndSwap::test_stale_write_is_rejected_and_logged`; `test_run.py::test_stale_write_rejected`; the real rejection in `state/rejections.jsonl` |
| Planted errors caught | `test_run_logic.py::ClaimChecks::test_planted_count_fails` and 6 others; 5 planted runs in `out/run-20261130-044309Z/planted-*/` |
| Fresh is not true | `test_run.py::test_day2_gone_posting_and_fresh_is_not_true`; 5 real 404s in `out/two-day-diff.md` |
| Lost update predicted, then triggered | `PREMORTEM.md` (prediction `1efc79b`, results `c6cdb4e`); `test_memory.py::test_unsafe_write_exists_only_for_the_premortem_and_loses_data` |
| Posting text is data | `test_run_logic.py::Notes::test_posting_text_is_data`, `::test_render_cannot_break_out_of_quote`; `out/premortem/result.json` |
| Every remembered fact has a source | `edges.check_memory` on every read; 0 unlabeled facts in v1 and v2 |

## How

- **By hand:** *(to be done by me; see "Before I sign")*. Nothing in this folder has been checked by hand yet.
- **By a test I wrote before reading Claude's code:** **none.** Claude wrote all 50 tests. Tests-first in the git sense: `bacab72` (memory) and `12b1f6d` (diff/edges/claims/verify/notes) were committed and seen failing before the code. The tests in `test_liveness_scorers_plan.py` and `test_run.py` were written after the code. The closest thing I authored in advance is my JS3 hand labels (`labels/`), used by `agent.independence`.
- **By recomputation:** `agent/verify.py` recomputes every claim from the raw files instead of from the generator's outputs. `agent.memdiff` and `agent.independence` recompute the diff and the overlap from the history files.
- **With Claude's help:** Claude wrote the plan, all code, and all tests, ran every command, and drafted every document. A separate Claude subagent reviewed the plan.

## Not checked

1. **Sponsorship meaning.** The check confirms the quote exists, not what it says (`out/gap-sponsorship-misreading.txt`: a flipped reading passes). On the 15–16 shortlisted postings every claim was "not stated", so the meaning check never mattered here. On other postings it would.
2. **Whether "live" means the application is open.** The posting API returned 200 for 15 postings. Whether that implies the apply form works was not checked.
3. **18 of the 23 dropped postings** were not liveness-checked (budget). Memory records them as `listed: false` only.
4. **Pay is the first `$` range.** Not checked: whether it is the right tier for a US remote new grad, or base vs total.
5. **Injection influence.** Posting text cannot give orders, but it can raise its own score (the planted posting was kept by both workers).
6. **Notes and memory are not committed together.** The rejected rerun's notes stayed in `notes.json`.
7. **No human plan review.** The only reviewer was Claude.

## Not claiming

- That the shortlist is good. Job fit is JS3's measurement, and worker B confirms nothing: it shares all of A's errors.
- That a two-day diff over 3 boards says anything about other boards or longer periods. The two observations are 6.4 days apart, not one day.
- That the memory design is safe across machines. The lock is a local file, tested only in one process on one Mac.
- That a Claude-written summary would pass the checks. That test failed to run.

## Before I sign (my to-do)

- [ ] Run `python3 -m unittest discover -s tests -t .` and `python3 -m agent.verify out/run-20261130-044309Z` myself.
- [ ] Open 3 of the 5 "gone" postings' API URLs and one live one myself, and read their status.
- [ ] Read the sponsorship/pay quotes for 3 shortlisted postings against the posting text.
- [ ] Confirm or reject each row of `REVIEW.md`, and accept or reject the four new budget keys.
- [ ] Rewrite the docs in my own words; write "In my own words" in FRICTIONAL.md.

**Signed or withheld:** ____________________ (name, date)

## Driver's seat

| What Claude should do | What I should do | Why |
| :--- | :--- | :--- |
| Draft the plan and code, run the checks, find counterexamples (as reviewer), recompute numbers | Decide which plan changes to accept, which budgets to allow, and whether to sign | The plan and budgets decide what the agent is allowed to do. That decision is mine |
| Implement checks that read a different source from the generator | **Decide which check counts as independent** | Claude wrote both the generator and the checks, and a second Claude reviewed the plan. If Claude also decides that its checks are independent of its generator, that is the same author grading its own work. Example from this run: worker B *looks* like a second opinion, but it shares all of A's errors. Only someone outside the generator can rule which checks count |
| Mark seeded and replayed runs, keep failed attempts, log unplanned actions | Read the logs and confirm nothing was hidden | Honesty about verification is what I sign for |
| Never apply, email, log in, or send anything | Apply, if I want to, myself | The agent's action surface stops at reading |
