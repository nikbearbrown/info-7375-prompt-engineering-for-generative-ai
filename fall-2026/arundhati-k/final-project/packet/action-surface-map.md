# Action-surface map (packet document 3/10)

Arundhati K · INFO 7375 · Final Project · persona: fictional (see SOURCES.md)

> Skeleton written by Claude Code on 2026-12-13. The questions are quoted from the assignment brief (Chapter 15 packet
> list) and are **not** a proposed structure. Everything under **[ARUNDHATI]** is mine, in my own words. Later changes go
> under **Revisions** with a date.

**What the brief asks:** what the system can read, write, and send, and what authority each needs.

**[ARUNDHATI]**

*My text, sent in chat 2026-12-19, before 19:38 EST (commit 0082aae3), pasted verbatim by Claude Code (format sample for an invented library agent; facts list and test names from Claude).*

## What the system can read, write, and send

| Action / tool | Reads | Writes | Sends | Authority needed | Enforced where |
|---|---|---|---|---|---|
| `collect` | Public job postings from the two allow-listed job-board hosts | `data/raw/` | Nothing | Agent, maximum 3 requests per run | `test_fourth_board_request_is_refused`; host allow-list in `jsagent4/collect.py` (`ALLOWED_HOSTS`, line 16, checked at line 46) |
| `check_sponsor` | Sponsor CSV, aliases, and fixtures only | Nothing | Nothing | Agent, maximum 25 distinct employers per run | `test_check_sponsor_may_not_read_other_files`, `test_check_sponsor_may_not_write_or_send`, `test_budget_25_marks_the_rest_not_checked` |
| `decide` | The proposal and its fingerprint | `approvals/approvals.jsonl` | Nothing | Only me; I type the fingerprint prefix at the terminal | `run.py decide` (refuses unless stdin is a real terminal, line 128); `jsagent5/gate.py` `record_decision` (only `arundhati-k`, line 141; fingerprint-prefix check, line 146); `finalagent/approvals.py` signs the approval, and `act` refuses any unsigned or edited approval line (G9, `SignedApproval` tests) |
| `act` | Approved proposal, sponsor result, and live posting information for the required checks | `out/acts/` | Nothing externally; it prints URLs for me | Only after my valid approval and required checks pass | `test_changed_sponsor_result_blocks_before_any_live_check` (G8); live checks and approval gate in `run.py act` |
| Anything else (apply, email, log in, or other unsupported actions) | Not permitted | Not permitted | Not permitted | Denied | `test_unknown_tool_is_denied`, `test_no_tool_may_send` |

*Table replaced with my second version (sent before 19:38 EST, verbatim): "Enforced where" now names the tests. `collect` and `decide` enforcement locations added at my request before 19:39 EST (commit 73123c34) (wording by Claude Code, checked against the code). G9 signed-approval entry in the `decide` row added at my request after commit 41f008c1 (wording by Claude Code).*

## What it will never do, and why

- It will never submit a job application. Applying is a personal decision, and I want to review the role and submit it myself.
- It will never email recruiters or employers. A message sent in my name should be reviewed and written by me.
- It will never log in to job-board or employer accounts. The project uses public job-board data and does not need account access.
- It will never make an external action just because a posting looks suitable. It needs my explicit approval, and the required checks must pass first.

## Why authority sits where it does

The agent can collect public postings and check sponsor information within fixed limits because these steps only gather and evaluate information. It cannot approve its own proposals. I make that decision by typing the fingerprint prefix at the terminal, and the approval is recorded in the approvals log.

Even after approval, `act` checks the sponsor result again and performs the live checks before writing an action record. This matters because the posting or sponsor information could have changed since I approved it. The system prints the URLs for me to review; it does not apply, email, or log in on my behalf.


## Revisions
