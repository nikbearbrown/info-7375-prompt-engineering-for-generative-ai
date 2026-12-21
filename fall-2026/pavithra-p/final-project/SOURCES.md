# SOURCES

What I used, what I wrote, what Claude contributed, and third-party licenses. Drafted by Claude Code on 2026-12-18 from the commit history and the files.

## Tools and models

| Tool | What it was used for | Account |
|---|---|---|
| Claude Code CLI 2.1.337, model `claude-opus-5-5` | wrote the code and tests, drafted documents, ran commands; the model behind every live Claude run (`claude -p`, tools off) | my Northeastern account |
| A fresh Claude Code subagent | review 1 of the plan, before any code ([review/review-1-claude.md](review/review-1-claude.md)) | the same |
| ChatGPT | review 2 of the plan, before any code ([review/review-2-chatgpt.md](review/review-2-chatgpt.md)); a strict review of the zip of commit `9db28554` on 2026-12-20, before submission (not saved; it led to the last two on-screen notes in the demo and the tested-commit wording in README and STRANGER-RUN.md); reviews 4 and 5 of the whole project on 2026-12-19 ([review/review-4-chatgpt.md](review/review-4-chatgpt.md), [review/review-5-chatgpt.md](review/review-5-chatgpt.md)); earlier, suggested answers to the gate questions (see below) | my own account |
| Ollama 0.40.13, `qwen2.5:3b` | the local model in the dev and held-out runs | local, no account |
| Ashwin Sunil Thankachan, a classmate | the stranger run on 2026-12-20, its report and his own notes ([evidence/stranger-run/](evidence/stranger-run/ashwin-report-2026-12-20.md), [his notes](evidence/stranger-run/ashwin-notes-2026-12-20.md)); both say AI assistance was used from setup | his own Mac |
| Codex | listened to the finished demo recording on 2026-12-20 (Claude Code cannot hear audio) and found the "seventy days" slip that the first on-screen note covers | - |
| macOS screen recording, ffmpeg 9.0.2 | recording the demo; the pauses, volume, trim and on-screen notes | local |

ChatGPT and the gate: review 2 says the `GATE.md` it read had the answers it suggested earlier, in the same wording. I had changed my answers before pasting them into `GATE.md`; [review/responses.md](review/responses.md) records the point as disputed. The six answers in `GATE.md` are the ones I chose.

## What I did

- The six gate answers in [GATE.md](GATE.md), before any code (`76a494d3`).
- The controlled failure I predicted (GATE.md section 4), which is P1 in [packet/pre-mortem.md](packet/pre-mortem.md).
- My label review of all 31 cases, a second pass, and my reasons for H01 to H10 ([cases/LABEL-REVIEW.md](cases/LABEL-REVIEW.md); `f9a10c80`, `dd1838d9`, `47bf8b82`).
- My Expected lines before each scored run ([evidence/09](evidence/09-expected-before-live-runs.md), [13](evidence/13-expected-before-dev-rerun.md), [17](evidence/17-expected-before-heldout.md)).
- My decisions on the plan reviews where they are named in [review/responses.md](review/responses.md), for example building the full project with L4 and Ollama.
- My three lines in [packet/brief.md](packet/brief.md).
- In the controlled failure: my review note sent through `revise`, and my `approve` answers for attempts 71 and 72, typed at my own terminal ([casebook](evidence/controlled-failure/casebook.md)).
- My Frictional notes in [FRICTIONAL.md](FRICTIONAL.md).
- Pasting ChatGPT's review into Claude Code.

- My prediction before the strict review, my verdict on each of its 20 findings, and my Gap Account ([packet/audit-note.md](packet/audit-note.md)).
- My three answers and my decision in [packet/transfer-reflection.md](packet/transfer-reflection.md).
- In [SIGNOFF.md](SIGNOFF.md): the signature and my line in the driver's seat. Claude Code drafted the rest of that file from what ran.
- The demo recording (2026-12-20): I recorded it, typed approve both times at my own terminal, and narrated it in my own voice.

## What Claude Code contributed

- All code in `dryrun/` and `scripts/`, and all tests in `tests/`. The tests for most changes were written and run before the code, and saved failing and passing in `evidence/`; the exceptions are listed in [packet/evidence.md](packet/evidence.md) section 1.
- [PLAN.md](PLAN.md) v0.1 from my gate answers, and amendments A1 to A37.
- Drafts of the ten packet documents, apart from the lines marked as mine.
- The fixtures, the cases and their first labels, and [cases/SCORING.md](cases/SCORING.md). I reviewed every label.
- Pre-mortem entries P2 to P12.
- Running the tests, the evaluation runs, the controlled-failure trigger, `revise` and `apply`, and writing the evidence notes. Lines marked [reading] in those notes are Claude Code's interpretation.
- Judging each point of the two plan reviews, at my request ([review/responses.md](review/responses.md)).
- Removing my Mac's project path and username from saved evidence (replaced with `<project>`).
- This file, the README and the link checks.
- [STRANGER-RUN.md](STRANGER-RUN.md), from Ashwin's report and its own check of each of his six findings, and the A37 changes and tests that followed (2026-12-20). In return, Claude Code ran the offline checks of Ashwin's project for him, at my request, and wrote that report; it is not part of this project.
- On 2026-12-20, before submission: a fresh Claude Code subagent checked the whole project as a strict TA (read-only; its report is not saved), and Claude Code made the document fixes in `9db28554` from it, at my request.
- For the demo (2026-12-20): the step-through script that ran the commands with pauses, the narration script, which I asked it to change in several places and then read aloud, and the editing (pauses, volume, trim and the three on-screen notes, the last two after ChatGPT's strict review pointed out where my narration said more than the screen showed).
- In FRICTIONAL.md every entry is in my own words, pasted as I sent them (spelling fixed only). Claude Code added the date headings where I had not written a date, the Refs lines (commit and file pointers), and the two lists "What I expected before each run" and "Where to find it": in those, my Expected lines and my prompts are copied word for word from the commits and my chat, and the results and pointers come from the saved files.
- On 2026-12-18 Claude Code read the posted final-project folders of four classmates on the course repository, to compare scope. Nothing was copied from them, and their code was not run. On 2026-12-19 it read the six posted folders again, and two README ideas came from them: the sparse clone (pavan-m's stranger run found the full clone slow; yash-s's README uses a sparse clone) and a "where each required part lives" table like the one in tushar-p's README. The text and the table's contents are ours.

## Course and background material

- The assignment brief (`assignments/assignment-final-project.md`) and Chapter 15 of the course book (the packet, the casebook fields).
- My October pitch ([../final-project-film/PROJECT-BRIEF.md](../final-project-film/PROJECT-BRIEF.md)).
- A real Claude reply from 2026-10-11 and my test of it ([evidence/background](evidence/background/README.md)).

## Third-party software and licenses

Nothing third-party is copied into this folder. These are used at run time:

| Software | License | How it is used |
|---|---|---|
| Python 3.13 and its standard library | PSF License | the whole project |
| SQLite (through Python's `sqlite3`) | public domain | `state/dryrun.sqlite` |
| Docker Engine (Docker Desktop on macOS) | Apache 2.0 (Docker Desktop has its own subscription terms) | the sandbox |
| Alpine Linux image, pinned by digest, with BusyBox | Alpine packages under their own licenses; BusyBox under GPL-2.0 | pulled by Docker at run time, not stored in the repo |
| Claude Code CLI | Anthropic's terms | live Claude runs |
| Ollama | MIT | local model server |
| `qwen2.5:3b` | Qwen Research License (read from the model's license file on my Mac, 2026-12-18) | evaluation only; not stored in the repo |
