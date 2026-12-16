# Job-Search Agent 4 — The Plan, the Evidence, and the Memory

> **Job-Search Agent 5 is in [fall-2026/hsuan-t/js5-gate-register-run/](fall-2026/hsuan-t/js5-gate-register-run/README.md).**
> This README is the JS4 one; JS5 builds on the code described here.

JS4 watches Stripe and OpenAI for fictional persona Aarav Patel. It checks claims against saved responses and earlier state, then saves both boards' updates in versioned memory. The submitted evidence includes a SEEDED replay of an earlier capture, a LIVE run, and scratch runs that test specific failures. [Plan](PLAN.md) · [Tool evidence](EVIDENCE.md) · [Memory](MEMORY.md)

## What I started from

I built on my own JS3 code, including the board adapters, permission policy, run budget, trace, and filter. The starting point was my working-repo merge `a3b769e`. The JS3 submission was course commit `7287f23`, with re-export `03c874e`. The JS3 README stays in [its course folder](../js3-filter-tool-score/). I used JS3 as the base and did not build from Reallocation Engine or Lectern.

## Language and toolchain

| Part | Tool |
|---|---|
| Language | Python 3.11.10 |
| JS4 runtime | Python standard library only |
| Tests | pytest 8.4.2. The dev requirements also install the older agent's optional API client. |
| Development helpers | Codex CLI 0.174.0 and Claude Code. JS4 runs without a model. [Contributions](SOURCES.md#js4) |

## Exact commands from a fresh clone

Run these from the course repository's JS4 folder. The replay commands use fresh scratch paths so they also work when the submitted state is already in the checkout. The command examples create new run folders. The facts script reads the original run folders listed in its source.

```bash
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/hsuan-t/js4-plan-evidence-memory
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest

# Read the saved evidence and recheck the plan review and pay pattern offline.
.venv/bin/python reports/js4_facts.py
.venv/bin/python reviews/verify_review.py
.venv/bin/python reports/js4_pay_recheck.py runs/js4-2026-12-06T183700Z/raw/stripe.json 8421452

# SEEDED baseline and LIVE follow-up in a fresh scratch directory.
seed=evidence/raw/2026-11-08T234257Z
.venv/bin/python -m job_agent.js4 --seeded-from "$seed" --state-dir state/js4-scratch/replay-pair
.venv/bin/python -m job_agent.js4 --live --state-dir state/js4-scratch/replay-pair

# SEEDED scratch premortem triggers.
.venv/bin/python reports/js4_premortem_trigger.py --gate off --state-dir state/js4-scratch/replay-gate-off
.venv/bin/python reports/js4_premortem_trigger.py --gate on --state-dir state/js4-scratch/replay-gate-on

# SIMULATED scratch injection demo: a fake fetcher, no network.
.venv/bin/python reports/js4_injection_demo.py --state-dir state/js4-scratch/replay-injection

# PLANTED count in a SEEDED scratch run.
.venv/bin/python -m job_agent.js4 --seeded-from "$seed" --state-dir state/js4-scratch/replay-planted --plant-summary stripe.fetched=99

# Expected refusal (004) on existing real state, before fetching.
.venv/bin/python -m job_agent.js4 --seeded-from "$seed"

# Expected stale_data refusal on a fresh scratch copy of the submitted real state.
cp -R state/js4 state/js4-scratch/replay-old-over-new
.venv/bin/python -m job_agent.js4 --seeded-from "$seed" --state-dir state/js4-scratch/replay-old-over-new
```

The LIVE command makes 7–10 request attempts when it reaches the full detail sample, subject to the time limit. Early errors or a smaller sample can reduce that count. It uses only the allow-listed hosts `boards-api.greenhouse.io` and `api.ashbyhq.com`. The submitted run made 7 requests. A live run on another day will produce different numbers. Use new scratch directory names for another reproduction. The original day 1 used the default `state/js4/` when it was empty. Repeating the day 1 command against existing real state is refused on purpose. [Budget and stops](PLAN.md#stop-conditions-and-budgets) · [Request evidence](evidence/js4/facts.txt)

## What ran

All runs below executed on 2026-12-06. Times are UTC. The capture date on a SEEDED run is the date of the saved response.

| What | When (UTC) | Mode | Result | Where |
|---|---|---|---|---|
| Day 1 baseline | 18:36:47 | SEEDED 2026-11-08 replay, real state | Zero requests. Both boards saved. | [Run](runs/js4-2026-12-06T183647Z/) |
| Day 2 follow-up | 18:37:00 | LIVE, real state | 7 requests. Both boards saved. Three sampled missing Stripe IDs returned 404. | [Run](runs/js4-2026-12-06T183700Z/) |
| Premortem, gate off | 18:37:14 | SEEDED, scratch | OpenAI's write erased Stripe's notes and seen records. | [Run](runs/js4-2026-12-06T183714Z/) · [Trigger output](evidence/js4/premortem_gate_off.txt) |
| Premortem, gate on | 18:37:15 | SEEDED, scratch | The gate rejected stale writes. The merged retry preserved both boards. | [Run](runs/js4-2026-12-06T183715Z/) · [Trigger output](evidence/js4/premortem_gate_on.txt) |
| Posting injection | 19:38:00 | SIMULATED (fake fetcher, no network), scratch | The notes kept the instruction as text and the summary fenced it. Re-run after the grading pass found the first version labeled its fake data `LIVE` (PLAN.md "Changes"). | [Run](runs/js4-2026-12-06T193800Z/) · [Demo output](evidence/js4/injection_demo.txt) |
| Wrong Stripe count | 18:37:17 | PLANTED, SEEDED, scratch | The recount contradicted and withheld 99. | [Run](runs/js4-2026-12-06T183717Z/) · [Output](evidence/js4/planted_run.txt) |
| Planted count on real state | 18:37:18 | PLANTED attempt, real state | Refused with `004` before any work: planted runs must use scratch. | [Output](evidence/js4/planted_refused_on_real_state.txt) |
| Repeat day 1 on real state | 18:37:18 | SEEDED replay attempt, real state | Refused with `004` before fetching, checking, or updating memory. | [Run](runs/js4-2026-12-06T183718Z/) · [Output](evidence/js4/repeat_day1_refused.txt) |
| Old capture over a copy of real state | 18:37:29 | SEEDED, scratch copy | Both boards refused with `stale_data`, with expected 4 and actual 4. | [Run](runs/js4-2026-12-06T183729Z/) · [Write log](state/js4-scratch/old-over-new/writes.jsonl) · [Output](evidence/js4/stale_data_refused.txt) |
| Clean-copy check of the final commit | before submitting | fresh `git archive` copy, new venv | Tests and the offline README commands, outputs compared with the committed files. | [Log](evidence/js4/clean_copy_check.txt) |
| Clean-copy LIVE check | 18:46:04 | LIVE, scratch state in a temporary copy of `ae43b01` | The README live command worked from a fresh copy: 7 requests, both boards ok. The folder was temporary; its request rows and summary header were saved. | [Output](evidence/js4/clean_copy_live_run.txt) |
| Hand check of five raw results | before signing | by hand | See the sign-off. Note: in `evidence/js4/planted_run.txt`, `stale_data_refused.txt`, `repeat_day1_refused.txt` and `planted_refused_on_real_state.txt` the local folder prefix before `runs/` was removed by hand; the outputs are otherwise unchanged. | [Script](reports/js4_hand_check.py) · [Output](evidence/js4/hand_check.txt) |

## Where each part of the brief is

| Brief | Where |
|---|---|
| Step 1 — plan before running, review, and changes | [Plan v2 and Review](PLAN.md) · [Claude's review](reviews/plan-review-claude-2026-12-06.md) · [Verification output](reviews/verify_review.out.txt) |
| Step 2.1 — evidence matrix, actual checks, planted error | [Tool evidence](EVIDENCE.md) |
| Step 2.2 — versions, stale write, diff, and fresh is not true | [Memory](MEMORY.md) · [Real state](state/js4/) |
| Step 2.3 — shared notes, premortem trigger, and injection | [Premortem](PREMORTEM.md) · [Trigger and injection results](MEMORY.md#premortem-trigger) |
| Step 3 — sign-off and driver's seat | Below |
| Code, tests, contributions, and friction log | [JS4 code](job_agent/js4/) · [Tests](tests/test_js4.py) · [Sources](SOURCES.md) · [Friction log, JS4 part](FRICTIONAL.md#js4-the-plan-the-evidence-and-the-memory) |

## Tests

The full suite passed all 351 cases. The new cases are in [`tests/test_js4.py`](tests/test_js4.py). Some functions cover more than one case through parameters.

| Area | Test names |
|---|---|
| Baseline, diff, and state refusal | `test_seeded_baseline_uses_no_fetcher_and_saves_provenance`, `test_new_missing_and_diff_with_failed_board`, `test_old_november_capture_cannot_overwrite_newer_state`, `test_repeat_seeded_run_refuses_default_state`, `test_invalid_shared_memory_is_run_scope_003` |
| Shared writes and interruption handling | `test_version_mismatch_rejects_before_snapshot_and_rename`, `test_premortem_reproduces_loss_and_versioned_merge`, `test_second_version_rejection_is_reported`, `test_snapshot_written_before_failed_rename_is_reported`, `test_watcher_join_timeout_marks_unconfirmed_files_unknown` |
| Claim checks and recounts | `test_planted_count_is_withheld_and_trace_retains_original`, `test_raw_location_remote_sponsorship_and_pay_checks`, `test_pay_range_with_cents_is_found`, `test_raw_trace_mismatch_gets_its_own_contradiction`, `test_greenhouse_total_mismatch_is_recorded_independently`, `test_wrong_stripe_control_id_has_separate_check` |
| Permissions, budget, and injection | `test_ashby_job_url_is_refused_by_policy`, `test_detail_budget_cuts_controls_after_missing_200`, `test_experiment_flags_require_resolved_scratch_state`, `test_injection_stays_inside_notes_and_summary_fence`, `test_list_retry_only_repeats_after_a_different_temporary_code`, `test_required_board_budget_exhaustion_has_exit_two` |

## Sign-off — Job-Search Agent 4

**Checked:**

- A wrong count is withheld and the trace keeps the original count, by `test_planted_count_is_withheld_and_trace_retains_original`.
- A stale write is refused, the gated retry preserves both boards, and the older capture cannot replace newer memory, by `test_version_mismatch_rejects_before_snapshot_and_rename`, `test_premortem_reproduces_loss_and_versioned_merge`, and `test_old_november_capture_cannot_overwrite_newer_state`.
- The pay pattern reads the saved format with cents, and posting instructions stay in data fields and fences, by `test_pay_range_with_cents_is_found` and `test_injection_stays_inside_notes_and_summary_fence`.

**How:**

- By hand: `reports/js4_hand_check.py` prints the raw bytes behind five results the documents rely on, next to what the check concluded (read from `checks.json`): the 404 for Stripe 5601879 and its absence from today's list, the 200 control 5416444, the `$193,149.00` salary text, the `Hybrid` / `isRemote: true` conflict on an OpenAI posting, and the "must be U.S. citizens" sentence the JS4 phrase list caught. I ran it and read all five on 2026-12-06 (14:48 ET). Items 1, 2, 4 and 5: the raw data matches what the check concluded. Item 3: the raw text does have a range, so the check's `insufficient` was wrong; that is the pay-pattern bug already logged in PLAN.md "Changes after the plan was written" ([output](evidence/js4/hand_check.txt)).
- By the tests named above: written with Codex while building, and run again in a clean copy of the final commit ([log](evidence/js4/clean_copy_check.txt)).
- By recomputation: `reports/js4_facts.py` recounts every number in EVIDENCE.md and MEMORY.md from the raw run and state files; `reviews/verify_review.py` recomputes every number the plan review quoted. Both outputs matched the committed files in the clean copy ([log](evidence/js4/clean_copy_check.txt)).
- With Claude's help: Claude reviewed the plan, ran the recorded runs, found and fixed the pay check, and edited code and docs. [Contributions](SOURCES.md#js4)

**Not checked:**

- I have evidence from one LIVE day. Day 1 is a SEEDED replay of the earlier capture.
- Ashby `still_live` uses list membership only. There was no separate Ashby detail check.
- The work-authorization phrase list had 0 hits in the kept postings. I did not measure it against hand labels, so the miss rate is unknown.
- The `flock` test covered two threads in one process. I did not test two processes.
- I did not trigger a crash between file commits or exercise Ctrl-C by hand.
- By hand I read only the five results above, not every check row.
- The detail 404 trace reused board code `101`. The check rows distinguish detail from list evidence, but the trace code itself does not.

**Not claiming:**

- That `listed` proves a job is open for applications.
- That the kept postings fit Aarav.
- That the two watchers are independent judges.
- That the detail 404 rule holds for every Greenhouse board.

Signed: Hsuan-Hung (Isaac) Tai, 2026-12-06

## Driver's seat

In JS4 I set the direction and made the decisions, Codex did most of the building, and Claude reviewed, ran the recorded runs and edited. The table says who owns each step.

| Task | What Claude does | What I do | Why |
|---|---|---|---|
| Write the plan | Suggest steps, evidence, and limits. | Set scope and approve what the run may do. | I own the permissions and budget. |
| Review it | Find gaps and give counterexamples. | Decide which criticisms to accept and what changes. | I own the plan's decisions. |
| Verify the review | Provide leads and explain its criticism. | Check each lead against code and saved data. | The review needs evidence I can point to. |
| Build the checks | Help implement and debug them. | Specify what should fail and review the tests. | A passing test only answers the question it asks. |
| Choose which check counts as independent | Trace the inputs and show shared code. | Decide which failures the check can catch. | I judge whether the check reads a different source or just uses different code. A model cannot certify its own independence. |
| Decide the premortem | Suggest a race and help build a trigger. | Choose the failure and say what would confirm it before the run. | I need a prediction I can compare with the outcome. |
| Run the live day | Run the commands and save the files. | Approve the live run and confirm which evidence it produced. | The run mode and capture time determine what the evidence can show. |
| Read the outputs | Recount results and flag anomalies. | Inspect the evidence behind the claims I rely on. | An aggregate count can hide a bad check. |
| Sign | Draft the wording and list gaps. | Sign or withhold. | My signature is where I accept or reject the judgment about the checks and their limits. |

<!-- agent-loop: verify skill -->
## Operate and verify (for agents)

How to launch, check, drive and observe this project: [docs/skills/verify-job-search-agent/SKILL.md](docs/skills/verify-job-search-agent/SKILL.md). What it can do, one page per feature, each marked draft or proven: [docs/skills/verify-job-search-agent/features/README.md](docs/skills/verify-job-search-agent/features/README.md).
