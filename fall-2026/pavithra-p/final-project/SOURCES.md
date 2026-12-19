# SOURCES

What I used, what I wrote, what Claude contributed, and third-party licenses. Drafted by Claude Code on 2026-12-18 from the commit history and the files.

## Tools and models

| Tool | What it was used for | Account |
|---|---|---|
| Claude Code CLI 2.1.337, model `claude-opus-5-5` | wrote the code and tests, drafted documents, ran commands; the model behind every live Claude run (`claude -p`, tools off) | my Northeastern account |
| A fresh Claude Code subagent | review 1 of the plan, before any code ([review/review-1-claude.md](review/review-1-claude.md)) | the same |
| ChatGPT | review 2 of the plan, before any code ([review/review-2-chatgpt.md](review/review-2-chatgpt.md)); earlier, suggested answers to the gate questions (see below) | my own account |
| Ollama 0.40.13, `qwen2.5:3b` | the local model in the dev and held-out runs | local, no account |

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

Still mine to write: the prediction and judgments in [packet/audit-note.md](packet/audit-note.md), its Gap Account, [packet/transfer-reflection.md](packet/transfer-reflection.md) with my decision, the sign-off, the driver's seat, and the recording's narration.

## What Claude Code contributed

- All code in `dryrun/` and all tests in `tests/`. The tests for each change were written and run before the code, and saved failing and passing in `evidence/`.
- [PLAN.md](PLAN.md) v0.1 from my gate answers, and amendments A1 to A32.
- Drafts of the ten packet documents, apart from the lines marked as mine.
- The fixtures, the cases and their first labels, and [cases/SCORING.md](cases/SCORING.md). I reviewed every label.
- Pre-mortem entries P2 to P12.
- Running the tests, the evaluation runs, the controlled-failure trigger, `revise` and `apply`, and writing the evidence notes. Lines marked [reading] in those notes are Claude Code's interpretation.
- Judging each point of the two plan reviews, at my request ([review/responses.md](review/responses.md)).
- Removing my Mac's project path and username from saved evidence (replaced with `<project>`).
- This file, the README and the link checks.
- Claude Code organized my Frictional notes into dated entries and added the Refs lines (commit and file pointers); the experiences and wording are mine.
- On 2026-12-18 Claude Code read the posted final-project folders of four classmates on the course repository, to compare scope. Nothing was copied from them, and their code was not run.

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
