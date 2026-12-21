# Data boundary

> Drafted by Claude on 2026-12-17 and updated 2026-12-20, from the code that ran on 2026-12-20 and the files in this folder.
> Labels checked by Lavanya R on 2026-12-20 against the final-project assignment's "Privacy and boundaries" rules; no label was changed. Retention commitments are Lavanya R's.
> Labels use the assignment's five classes: public, synthetic, internal, personal, unknown.

## What the system reads, stores and sends

| # | Source or file | Label | Where it comes from | Where it goes | Kept / deleted |
|---|---|---|---|---|---|
| 1 | Fixture READMEs and code, `fixtures/dev`, `fixtures/heldout`, `fixtures/failure`, `fixtures/smoke` | synthetic | Written by Claude to Lavanya R's fixture table ([notes](../notes/2026-12-15-fixture-plan-v1.md)); no real project | copied into a throwaway container; README text is sent to Claude (row 6) | kept in the repo |
| 2 | `greetlib` 1.0.0, a made-up package (`fixtures/_index/`) | synthetic | built by [`build_index.py`](../fixtures/_index/build_index.py) | served on an internal Docker network only | kept in the repo |
| 3 | Docker image `python:3.11-slim` | public | Docker Hub, pulled once with `docker pull` before the build; the checker itself never pulls (`--pull never`) | runs every sandbox and the index | stays in the local Docker cache; not in the repo |
| 4 | Receipts, `report.md`, `trace.jsonl` under `out/` | synthetic | produced by runs on rows 1–2 | the repo | kept in the repo as evidence |
| 5 | Lavanya R's rules, cases and decisions, `notes/` | internal (course work, Lavanya R's own writing) | typed by Lavanya R, saved unchanged | the repo | kept in the repo |
| 6 | Prompts and Claude replies, `out/*/claude/`, `evidence/claude/` | synthetic content, model output | the prompts contain only fixture README text, receipts, and (for failed steps) the working directory and fixture file names; replies from `claude -p` (model `claude-opus-5-5`) | **leaves the machine**: each prompt goes to Anthropic through the Claude Code CLI under Lavanya R's university sign-in | replies kept in the repo; Anthropic's retention: **unknown** (governed by the university's agreement, not checked) |
| 7 | Approver name in `approval.json` and the gate transcript | personal (the approver's name as typed: `lavanya` once, `lavanya rajesh` three times) | typed at the gate | the repo | kept, because it is the record of who approved |
| 8 | macOS username and machine name in saved terminal output and test tracebacks (4 files in `evidence/gate/`, 9 files in `evidence/test-runs/`) | personal | printed by the shell and by Python's tracebacks | the repo | username replaced with `USER` on 2026-12-19 and 2026-12-20 by Lavanya R's decision 6c, logged in [evidence/REDACTIONS.md](../evidence/REDACTIONS.md); the machine name in the gate transcripts is kept, by Lavanya R's decision ([notes](../notes/2026-12-19-answer-key-decisions-2.md), item 5) |
| 9 | The demo video (not in the repo; Google Drive) | personal (the terminal prompt shows the macOS username and machine name) | screen capture by Lavanya R | Google Drive, shared by link | left visible by Lavanya R's decision; link and copy kept until 2027-01-31 (see below) |
| 10 | The stranger tester's name in [STRANGER-RUN.md](../STRANGER-RUN.md) and their PowerShell output in [evidence/stranger-run/](../evidence/stranger-run/2026-12-20-windows-terminal.txt) | personal (a third person) | the tester, who agreed to be named and to share the terminal output for this report | the repo | kept as the stranger-run evidence; the tester's Windows username is replaced with `TESTER` ([REDACTIONS.md](../evidence/REDACTIONS.md)); the tester can ask Lavanya R to remove the name |

## What never enters

- No real README, résumé, contact, message or conversation transcript. The October pitch's real
  `webapp` README is **not** in this project.
- No host folder is mounted into a container, and no host environment variable is passed in
  ([`checker/sandbox.py`](../checker/sandbox.py)). `ANTHROPIC_*` variables are dropped before each
  Claude call ([`checker/claude_call.py`](../checker/claude_call.py)).
- No credentials or API keys. Claude is reached through the signed-in CLI, not a key in a file.
- No internet from inside a container: `--network none`, or an internal Docker network whose only
  other member is the local index ([`checker/services.py`](../checker/services.py)).

## Retention and deletion

- Containers are deleted when each run ends, including after a crash; index networks are removed
  (tested in [`tests/test_sandbox.py`](../tests/test_sandbox.py) and [`tests/test_services.py`](../tests/test_services.py)).
- Claude calls run with `--no-session-persistence` from an empty temporary folder, so the CLI keeps
  no local session of them.
- Everything under `out/` and `evidence/` is kept on purpose, as the evidence for the packet. To
  delete a run, delete its `out/<run>/` folder; nothing else refers to it except the packet's links.
- I will keep `out/`, `evidence/` and the `final-project/` GitHub folder until 2027-06-30 for grading and follow-up. On that date I will delete the local copies and remove the folder from the active GitHub branch. I will arrange with the repository owner to remove its history if I do not control the repository. Copies already downloaded or retained by the platform may remain.
- I will keep the demo MP4 and its sharing link until 2027-01-31. On that date I will revoke the link and delete the copy I control from the hosting location. I will not commit the MP4 to git.
- The demo recording stays out of git (`*.mp4` in [`.gitignore`](../.gitignore)).

## If someone else's README were ever checked

Not done in this project. It would add: whose README it is, their consent, and how they could
contest a "fail". Until then the system runs only on the synthetic fixtures above.
