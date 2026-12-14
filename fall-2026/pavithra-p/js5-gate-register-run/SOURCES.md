# SOURCES: Job-Search Agent 5

## What I used

| Source | Used for | Terms |
|---|---|---|
| The JS5 assignment brief and course Chapters 13 to 15, with the packet validator in `lessons/15-supervised-capstone/code/main.py` | the task, the six fields of a decision, the 8-item casebook, the packet names | course material |
| My JS4 work, `fall-2026/pavithra-p/js4-plan-evidence-memory/` at `f7b22a6` | the agent, copied unchanged (`MANIFEST.sha256`), its memory (SEEDED) and its saved responses | my own work |
| My JS1 to JS3 work at the same commit | the contract, the gate, the filter and my hand labels, linked from `packet/` | my own work |
| [Greenhouse Job Board API](https://developers.greenhouse.io/job-board.html) | Pinterest and Figma: the agent's lookups and the independent check (posting URL and list) | public, no login, GET only |
| [Lever Postings API](https://github.com/lever/postings-api) | Spotify: the same two routes | public, no login, GET only |
| Ashby public job posting API, `api.ashbyhq.com/posting-api/job-board/{board}` | Ramp: list only | public, no login, GET only |
| [The Reallocation Engine](https://github.com/nikbearbrown/the-reallocation-engine) `search/examples/aarav-patel/`, commit `d08afdd` | the fictional persona (renamed Rohan Mehta in JS1) | course repository |
| Python 3.13 standard library | all code and tests | PSF licence |
| Claude Code (2.1.337), model `claude-opus-5-5` | the build (below), and `claude -p` for steps S6 and S9 of the live run L1 | my NEU Claude Code access |
| A fresh Claude Code subagent | Reviewer 1 of PLAN.md v1.0 (`review/review-1-claude.md`); the check of v1.1 against both reviews (amendment A4) | same model as the builder, so not fully independent |
| ChatGPT | Reviewer 2 of PLAN.md v1.0 (`review/review-2-chatgpt.md`); sample answers I looked at for reference; a grading pass of the finished folder on 2026-12-13 | my own account |
| The course AI policy, [AI Policy for Professor Bear's Courses](https://youtu.be/8Ut0Cdl6vMw?si=9w3aEpt1ZyAR4Kiz), linked from the brief | the rule this disclosure follows: say what AI did and what I did | course material |

## What Claude Code did

* Drafted PLAN.md, APPROVAL.md, REGISTER.md, FAILURE.md, CLAIMS.md, README.md, this file and the `packet/` documents, from my predictions, my decisions and the records.
* Proposed the 20 evaluation cases, their expected results and reasons, and its own prediction for each, before the run.
* Wrote all code in `agent5/` and `independent/` and the 45 new tests, and ran every test, run, release and check except my reviews.
* Drafted the dated entries in FRICTIONAL.md and the review prompt I sent to ChatGPT.
* Found and fixed the terminal bug that refused my first real review, and wrote the recover command during the drill (FRICTIONAL.md, 2026-12-13; PLAN.md A5).
* Fresh Claude Code subagents graded the folder against the brief three times on 2026-12-13 (audit/grading-pass-1-2026-12-13.md and audit/grading-pass-2-2026-12-13.md are saved; the third, final pass led to the last wording fixes). The first led to amendment A5 and claims C17 to C21.
* After the audit, changed the gate so release rechecks the scope and revoke, pause and unpause need my name at a terminal (PLAN.md A6).
* A second fresh Claude Code subagent audited the folder on 2026-12-13 (audit/claude-audit-2026-12-13.md). Claude Code explained each finding to me and suggested a verdict; the verdicts in packet/audit-note.md are mine.
* For L2: drafted a sample of my Expected line, quoted each posting's requirements from L2's saved copies into our chat while I reviewed, drafted both review notes as samples, which I used, and added claims C24 to C26 to the checker.
* After the ChatGPT grading pass, repeated its two gaps in memory (evidence/js5/two-gaps-planted.md) and drafted the line that limits my Narrow decision, which I accepted as written.
* After L2 and the ChatGPT pass, wrote four gate fixes and five offline tests (PLAN.md A8), with the expected results written first, and kept the exact code L2 ran in evidence/js5/l2-code/.
* Showed sample lines for the shape of my decision and reflection. My lines are my own words; the phrase "the terms-of-use question" comes from those samples.

## What I made

* My predictions, my five tests and my attention budget, in my own words, committed alone (`9b1993f6`), 11 minutes before the first JS5 code ran; git cannot show which was drafted first.
* My response to each review point, given when I approved plan v1.1; my choice of the drill posting; my choice to skip a second ChatGPT review of the plan.
* My confirmation, in two replies before the run, of the expected results Claude Code drafted for the evaluation set (`33030649`; `evalset/check-sheet.md` shows what changed and who decided).
* Every decision in `approvals/decisions.jsonl`: I typed each one at my own terminal on 2026-12-13, including the drill approval I gave on purpose. I also revoked that approval after the audit (`approvals/revocations.jsonl`).
* My Expected for L2, in my words after a sample, committed alone before L2 ran (`d5c4a66e`), and my choice on each L2 posting.
* My hand checks MANUAL-01, MANUAL-02 and MANUAL-05 (`evidence/js5/manual-checks.md`).
* My audit prediction (`e5af3b6c`, items 1 to 3 chosen from Claude Code's list, item 4 in my words), my judgment of each audit finding, my decision, my transfer lines, my Stop-rule line, my Learned, Still open and Next step lines, and the sign-off.
* For some of my lines I asked ChatGPT for sample answers as a reference, and changed them before using them.
* I approved every commit before it was made, in chat with Claude Code (C21, unsupported: no record of those approvals is in this folder).
