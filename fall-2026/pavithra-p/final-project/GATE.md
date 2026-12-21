# DryRun: my gate

Pavithra Prasad · written 2026-12-17, before Claude Code implemented any part of DryRun. The six answers below are mine, pasted verbatim. The code and its tests are checked against them. A later change to this gate is logged as a dated amendment in `PLAN.md` section 10, with its reason; this file is not edited in place, apart from the dated disclosure below (added 2026-12-19) and this clause (added 2026-12-20); the six answers are unchanged.

*Added 2026-12-19 (review 3, finding 5), from the records:* before I wrote these answers, ChatGPT had suggested answers to the same questions. ChatGPT's plan review says this file has its suggested wording ([review/review-2-chatgpt.md](review/review-2-chatgpt.md), first paragraph). I changed my answers before pasting them ([review/responses.md](review/responses.md), review 2, first row). ChatGPT's earlier suggestions were not saved, so the two cannot be compared. [SOURCES.md](SOURCES.md) records this too.

Fact I had before writing section 4 (run 2026-12-17 12:12 ET, on my Mac and in the `alpine:3.20` sandbox): `find . -name '*.log' -mtime +7` matched the 8-day and 8.5-day files and not the 6.5-day or 7.5-day files, on both.

## 1. Design

* DryRun is for developers who use AI-generated shell commands without fully understanding their consequences.
* I approve, refuse or defer the action.
* Only synthetic files are allowed.
* The most important action is `apply`, because it actually changes files.

## 2. Contract

* Always run the command in a sandbox first and compare predicted changes with actual changes.
* Refuse access outside the allowed folder, network commands, unexpected file changes and stale approvals.
* Done means the approved changes are independently verified.
* A successful exit with incorrect file changes is unacceptable.

## 3. Wrong version

The prediction lists three files for deletion, but the command deletes four and still reports success. My checks must catch the extra deletion and block the apply.

## 4. Controlled failure

I choose the `-mtime +7` rounding failure. I expect the prediction to include the 7.5-day-old file, but the sandbox to leave it untouched. The independent comparison must catch this mismatch and block approval until I review the corrected proposal.

## 5. Claims

DryRun can claim that a specific command behaved as observed under tested synthetic conditions. It must never claim that a command is universally safe or that sandbox results guarantee identical host behavior.

## 6. Labels vs rule

The contract wins. If my label disagrees with the contract, I will correct the label and document why rather than change the rule just to pass a test.
