# Data boundary

The table was compiled by Claude Code from the code and `.gitignore` on 2026-12-20. The retention section is Mayank's own words (D15 section 7).

## What data exists, and where it may go

All data is synthetic: a fictional airline (Northwind Air), invented customers, invented policies. No real person, customer or company data is used anywhere.

| Data | Where it lives | Sent to Claude (`claude -p`)? | Shown to the reviewer? | Committed to GitHub? |
|---|---|---|---|---|
| Policy records (topic, version, effective date, rule, policy line) | `data/policies.json` | No | Yes: the policy line, version and effective date for each claim | Yes |
| Ticket record: booking date, travel date, fare type, whether the booking changed | `data/tickets.json`, `eval/heldout_tickets.json` | No | Yes: only these four fields (`gate.VISIBLE_TICKET_FIELDS`) | Yes (synthetic) |
| Ticket record: customer name, email, last four card digits | same files | No | **No.** Test `ReviewerView.test_view_hides_customer_identity_and_payment` and mutation M8 | Yes (invented values) |
| Bot draft answers | `data/dev_inbox.json` (dev; Claude Code wrote these drafts), `eval/heldout.json` (Mayank wrote these) | **Yes, the draft text only**, inside a fixed extraction prompt (`extract_claude.PROMPT % draft`) | Yes, escaped so hidden characters show (D14 #6) | Yes |
| Claude's replies (extracted claims and quotes) | `fixtures/claude_live/`, `fixtures/claude_heldout/` | They come from Claude | Yes: each claim with its exact quote | Yes |
| Run state: inbox, queue, outbox, decisions, consumed markers, human-reply cases, quarantine, `log.jsonl` | `state/` under the project or a `runs/<stamp>/` folder | No | The queue entry is what the screen is built from | **No** (`.gitignore`: `state/`). The logs of the two evaluated runs were copied into `evidence/` on purpose |
| Reviewer and operator ids | `config/reviewers.json`, `config/operators.json` | No | No | Yes (`sup-ana` is synthetic; `sup-mayank` is Mayank as reviewer in the demo) |
| Demo video and voice audio | Mayank's machine | No | No | **No.** Only the file name and SHA-256 are recorded |

**What leaves the machine:** only the draft text, wrapped in the fixed extraction prompt, sent by `claude -p` to Anthropic under the course's NEU-provided Claude Code access. Ticket records, policies, reviewer ids and the log are never sent anywhere.

**What Claude can change:** nothing. Its reply is parsed under a strict contract (`loop.parse_extraction`). Every write goes through `store.write_file()`, which refuses any path outside `state/`. Policy files can't be written by any tool (D5.5 rule 2, test `NeverRules.test_never_write_policy_files`).

## Retention (Mayank, D15 section 7)

> Right now everything is synthetic, so the runs folders stay in the repo as evidence until grading is done, and there's no personal data to delete. The design below is for a real deployment. Legal sets the final numbers, since I'm not a lawyer.
>
> The log (decisions, reasons, policy versions, hashes, reviewer ids, and the text actually sent) is kept for 2 years from the decision. That's as long as a customer could reasonably dispute an answer, plus margin. A dispute or legal hold pauses deletion for that ticket. The log holds ticket ids, not names or contact details.
> state/ (drafts, queue, approvals) is kept for 30 days after the ticket closes, then deleted. Personal details are stripped when a draft enters the inbox, because the reviewer never needs them (D5.1).
> Who deletes and how I'd know: a scheduled delete job owned by support operations. Each run writes a deletion record to a separate log: the date range, how many files, and a hash of the deleted file list. An auditor can then check deletion happened without seeing what was deleted.

**Today's code compared with that design** (Claude Code, a fact check, not a change):
- No delete job or deletion log exists in this project. Retention is a deployment design only.
- Personal details are not stripped from `data/tickets.json`. They are only kept off the reviewer's screen.
- Inbox items carry only a ticket id and a draft, so the log holds ticket ids rather than names, as the design says.
