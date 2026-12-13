# SOURCES.md - JS5: the gate, the register, and the supervised run

> Draft by Claude for Vrajesh to review and rewrite.

## What this work started from
- **Early Bird, JS1 to JS4**, in this repository under `fall-2026/vrajesh-n/js1-...` to `js4-plan-evidence-memory/` (JS4 commit `9fe7291`). JS5 copies from JS4: `earlybird/` (board parsers, rule R1-R5, claim labeler, verifier, lookups, allow-list policy, budgets), `config/boards.json`, the persona `data/resume/rohan-desai.example.json`, `tests/fixtures.py`, and the saved listings for 2026-12-05 and 2026-11-01.
- **Not used:** the Reallocation Engine and Madison. No outreach drafts were written.

## Data
- Saved listings: public job-board JSON from Greenhouse, Lever and Ashby (fetched in JS2 on 2026-11-01 and JS4 on 2026-12-05); gate lookups on 2026-12-13 are public single-posting answers (all GET, allow-list, no redirects).
- Fictional postings (group F) exist only in `eval/build_skip_set.py`.
- The persona is fictional. Vrajesh's real résumé, contacts and conversation transcripts are not in this folder.

## External software
- Python 3.13.3, standard library only. No packages installed.
- Claude Code and the model `claude-sonnet-5-5` wrote the code and drafts. One fresh Claude subagent reviewed the packet (`audit/`). An automated security-review hook in the author's environment flagged three problems in the committed gate code after the first commit; what changed because of it is in `audit/` and `review/3-` to `review/6-`.

## What Claude contributed, and what Vrajesh did

| Part | Claude | Vrajesh |
|---|---|---|
| `APPROVAL.md` | drafted v1 | answered the three open questions with "defaults OK" (24 hours, 10 items, Ashby deferred unless accepted by name) on 2026-12-06 |
| Choices | proposed options | chose a fresh Claude subagent as reviewer, the dead-posting failure, and "a named TA or classmate" for escalation (not yet named) |
| `gate/`, `tests/test_gate.py`, `eval/`, `controlled-failure/`, `scripts/` | wrote all of it; tests before code | read the outputs; wrote no code |
| Evaluation set group E labels | chose the six "should skip" postings **after seeing what the rule kept**, with a quoted reason each | to confirm or overrule |
| `REGISTER.md`, `README.md`, `REPORT.md`, packet 01-08 | drafted | to review and rewrite; consent and escalation answers are his |
| Audit (`audit/`) | wrote predictions first, ran the reviewer, summarised | to judge each finding genuine or false positive |
| `SIGNOFF.md`, packet 10, `FRICTIONAL.md`, the decision | list facts | **his words** |

## Not claimed
No part of this agent applies, emails, messages or logs in. Any Claude response quoted in this folder is one that was received on the date given.
