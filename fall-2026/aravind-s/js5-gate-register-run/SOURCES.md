# Sources (JS5)

JS4's sources are in [js4/SOURCES.md](js4/SOURCES.md), JS3's in [js3/SOURCES.md](js3/SOURCES.md), JS2's in
[js2/SOURCES.md](js2/SOURCES.md) and JS1's in [js1/SOURCES.md](js1/SOURCES.md); what they list still applies to the
code JS5 builds on.

**AI use:** I built JS5 with Claude Code (Claude Opus 5.5, `claude-opus-5-5`) as my AI coding agent. It wrote the
gate's code and tests, the checkers and tools, and drafts of the documents from my rough notes and the record; the
rules, labels, predictions, decisions, approvals, verdicts and Gap Account are mine, and each document says which
parts are which.

## Claude subagents whose work is in the repo, each kept as a record

| What | When (UTC) | Record |
|---|---|---|
| The red-team attack on the gate: a fresh subagent that had not seen the gate being built | 2026-12-07, 04:40 to 04:59 | [js5/attack/2026-12-07T044037Z/](js5/attack/2026-12-07T044037Z/README.md): its brief and report, word for word |
| The independent checker, written from APPROVAL.md by a helper told not to open the gate's code, then brought to the approved 1.1 by a second | 2026-12-07, 04:39 to 05:10 and 22:47 to 23:03 | [js5/checker-helper/](js5/checker-helper/README.md): both briefs, word for word, and every file each opened |
| The outside review of the frozen commit c6129b2 | 2026-12-09, from 07:58 | [js5/review/2026-12-09T075807Z/](js5/review/2026-12-09T075807Z/README.md): its brief and 14 findings, word for word |
| A web-fetch subagent that read the three providers' public API docs and terms pages | 2026-12-09 | [js5/TERMS-OF-USE-2026-12-09.md](js5/TERMS-OF-USE-2026-12-09.md), condensed |

## What JS5 started from

My own JS4 agent (commit `ad94384`, 2026-12-05): JS2's loop and GATE.md, FILTER.md v1.1, JS4's search, memory and
claim checker, the memory in `state/` and the saved answers in `runs/`. No code from Lectern or the Reallocation
Engine.

## What was read or used

- The JS5 brief, "The Gate, the Register, and the Supervised Run" (INFO 7375, Fall 2026), and the course's chapters
  13 (the approval gate) and 15 (the supervised capstone: the packet, the claim-to-evidence graph and the Gap Account).
- The course's chapter 15 packet validator (`lessons/15-supervised-capstone/code/main.py`, `validate_packet`), run
  on [packet/](packet/) to check that all ten documents are present.
- The course's Frictional guide, for FRICTIONAL.md.
- Three public job-board APIs, read without a login, by the watchers and by the gate's fresh fetch at use:
  `https://api.ashbyhq.com/posting-api/job-board/openai`,
  `https://boards-api.greenhouse.io/v1/boards/verkada/jobs?content=true` (and the made-up board
  `no-such-board-js2-test`, which answers HTTP 404 on purpose) and
  `https://api.lever.co/v0/postings/palantir?mode=json`.
- The providers' public pages read on 2026-12-09: Ashby's public job posting API docs and Customer Terms of Service;
  Greenhouse's Job Board API docs, legal page and Master Subscription Agreement; Lever's postings API README and Terms
  of Service ([js5/TERMS-OF-USE-2026-12-09.md](js5/TERMS-OF-USE-2026-12-09.md)).
- Python's standard library only (3.12.14), and git.
