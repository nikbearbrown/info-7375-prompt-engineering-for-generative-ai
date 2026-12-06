# Sign-off: Job-Search Agent 4

Filled only from Deepak's AskUserQuestion answers of 2026-12-06 (private decisions 75 to 82),
word for word. Every answer below is an option Deepak picked, so each is marked "chosen from
options drafted by Claude Code". Claude Code (claude-opus-5-5) added the test and evidence paths.

## Checked
The properties Deepak counts as checked, each with the tests and evidence behind it. All tests in
tests/js4/ were written by Claude Code (claude-opus-5-5) on 2026-12-06. None was written by
Deepak.

- **"Stale write rejected"** (chosen from options drafted by Claude Code). Tests:
  `tests/js4/test_js4_cas.py::test_stale_write_is_rejected_and_nothing_is_written_or_merged` and
  `tests/js4/test_js4_pipeline.py::test_stale_write_based_on_v1_is_rejected_after_v2_exists`.
  Real run: evidence/memory/stale_write_demo.txt (exit 6, state byte-identical).
- **"Fresh is not true"** (chosen from options drafted by Claude Code). Test:
  `tests/js4/test_js4_pipeline.py::test_fresh_is_not_true_memory_v1_said_live_source_says_gone`.
  Real run: evidence/memory/fresh_is_not_true.txt (6 cases, 0 disagreeing).
- **"Planted error caught"** (chosen from options drafted by Claude Code). Tests:
  `tests/js4/test_js4_recount.py::test_planted_requests_used_is_caught` and
  `tests/js4/test_js4_recount.py::test_planted_board_count_is_caught`. Real run:
  evidence/checks/planted_error_recount.txt (the trace says 6, the summary says 99, exit 7).
- **"No lost update, injection"** (chosen from options drafted by Claude Code). Tests:
  `tests/js4/test_js4_cas.py::test_two_writers_on_the_same_version_exactly_one_is_accepted`,
  `tests/js4/test_js4_pipeline.py::test_two_workers_raced_and_no_update_was_lost`,
  `tests/js4/test_js4_injection.py::test_instruction_like_posting_is_flagged_and_stored_as_quoted_data`
  and `tests/js4/test_js4_injection.py::test_the_text_did_not_change_any_code_path`. Real run:
  evidence/workers/race_triggered.txt.

## How
"With Claude's help: Claude Code wrote and ran every test and script; I checked by choosing how to verify each review criticism, by the recomputation scripts (fresh_is_not_true.py, the recount) re-deriving results from committed files, and by predicting the premortem before it ran. No test was written by me before reading Claude's code." (chosen from options drafted by Claude Code)

Clarification, asked because Claude Code, not Deepak, ran those scripts: "Keep the clause as \"by reading the outputs of the recomputation scripts Claude Code ran (evidence/memory/fresh_is_not_true.txt, evidence/checks/planted_error_recount.txt)\"." (chosen from options drafted by Claude Code). So the recomputation part means Deepak read the outputs. He did not run the scripts.

## Not checked
- "86 of 102 gone candidates were never looked up (budget). Memory says unverified, not gone." (chosen from options drafted by Claude Code; runs/20261206T190004Z/js4/liveness.json)
- "The sponsorship check passed card-network 'Visa, Mastercard' text. What a quote means was never checked." (chosen from options drafted by Claude Code; evidence/checks/real_check_outputs.txt)
- "Location (and live, new) checks re-read the same raw document the producer used, so whether a location is true was never checked." (chosen from options drafted by Claude Code)
- "Concurrency was tested only as two threads in one process, never two processes or machines. Ashby liveness rests on list membership only." (chosen from options drafted by Claude Code)

## Not claiming
- "The two workers are not two independent opinions: same code, same rules." (chosen from options drafted by Claude Code)
- "JS4 does not say which postings suit Riley; no relevance scoring ran in JS4." (chosen from options drafted by Claude Code)
- "'stated' means a quote exists, not that the employer sponsors; 'not_stated' never means 'no'." (chosen from options drafted by Claude Code)

## Signed or withheld
"Signed: Deepak Kumaran T S, 2026-12-06" (chosen from options drafted by Claude Code)

---

# Driver's seat
What Claude should do, what I should do, and why deciding which check counts as independent stays mine.

Deepak's choice (decision 81, "Claude builds, I judge (Recommended)", chosen from options drafted
by Claude Code): "Claude: draft the plan, run the reviewer, write code, tests and checks, run the fetches inside the budget, record every number from files. Me: decide boards, budgets and the lock/marker changes; verify or reject each criticism; predict the premortem; say which checks are independent; sign or withhold."

| Part | What Claude should do (and did here) | What I should do (and did here) | Evidence |
|---|---|---|---|
| The plan | draft PLAN.md; run the separate `claude -p` reviewer | verify or reject each criticism (19 accepted, 1 rejected); approve the plan before the first run | PLAN.md sections 6 and 7; decisions 16-47 |
| Budgets and reopened decisions | never change a budget; stop and ask when the plan cannot be built as written | set the liveness cap, retries and the meaning of max_seconds; choose the lock and JS4-mode replacements | config/js4_budgets.json; PLAN.md section 8; decisions 15, 21, 40, 54, 55 |
| Code, tests, runs | write the code and tests; run the fetches inside the budget; commit each run before writing about it | — | jobwatch/js4*.py; tests/js4/; runs/20261206T190004Z/ |
| Premortem | trigger the predicted failure and report what happened | predict the failure before it is triggered | evidence/workers/premortem.md (92a7d36) before evidence/workers/race_triggered.txt (55d222d) |
| Which check counts as independent | list the checks and say what each one reads | decide: "Liveness + recount only" (decision 67) | EVIDENCE.md |
| Sign-off | fill this file only from my answers | sign or withhold | this file |

**Why deciding which check counts as independent stays mine:** "If Claude decides which of its own checks are independent, it is grading its own work; I am the one who has to trust the result, so the call has to be mine." (chosen from options drafted by Claude Code)
