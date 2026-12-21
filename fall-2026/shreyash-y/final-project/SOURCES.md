# SOURCES

## What this was built from

- **Python 3 and its standard library, only.** The firewall, agent, bench, evaluation and checks import nothing outside it. Python is under the PSF License.
- **The Model Context Protocol specification, revision 2025-06-18.**
  - The message shapes follow it: newline-delimited JSON-RPC 2.0 over stdio, `initialize`, `tools/list`, `tools/call`, `notifications/tools/list_changed`, `isError` results and `_meta`.
  - No code from any MCP SDK was used or copied. The framing, client and server in [mcpfw/jsonrpc.py](mcpfw/jsonrpc.py), [mcpfw/client.py](mcpfw/client.py) and [mcpfw/server.py](mcpfw/server.py) were written for this project.
- **Claude Code's headless mode, `claude -p`**, version 2.1.348. It is the live model in the agent loop, run with its own tools, settings and MCP servers switched off. It is a product, not a library, and nothing of it is included here.
- **The course.**
  - The final-project brief.
  - Chapter 15, "Supervised capstone": the ten packet names, the casebook's eight parts, the claim-to-evidence graph, auditing the reviewer, the Gap Account, the sign-off template, ship / narrow / defer / stop, and the driver's seat.
  - Read from the course repository on 2026-12-16 (`chapters/15-supervised-capstone.md`, `decks/Chapter 15 · Supervised capstone.html`).
- **Not used:** any of Shreyash's earlier assignments' code (JS1–JS5), and any real data. The October pitch, ClaimCheck, was dropped. The README says why, in his words.

## Data

| Data | Label |
|---|---|
| The workspace, saved pages and scenarios | synthetic: written by Claude Code for the bench |
| The fake key and decoys | synthetic: random for each run |
| Shreyash's answers, held-out cases and reviews | his own, published by him |

The full inventory is in [packet/data-boundary.md](packet/data-boundary.md).

## Who wrote what

| Part | Shreyash | Claude Code |
|---|---|---|
| **The decisions:** purpose, owner, rules, budgets, the 19 predictions, the failure to expect and to trigger, the persona | All of it, in his round-1 answers ([inputs/](inputs/)). Two came from options in Claude Code's questions, which he chose: the trigger in D2 is option (b) of three it offered, and the persona's name, Jordan Rivera, is the default its question F1 suggested. | Wrote the questions, including those options. Wrote readings R1–R11 where the answers were silent, marked for him to confirm. |
| **Contract and tests** | His predictions are the tests' expected values, unchanged | Wrote [contract/CONTRACT.md](contract/CONTRACT.md) and the tests from his answers, and committed them while they failed |
| **Code:** about 4,650 lines of Python, plus about 1,780 lines of tests, at v1.2 on 2026-12-19 (`wc -l` over the `.py` files in `mcpfw`, `agent`, `bench`, `evals` and `tools`, and in `tests`) | None of the code lines | All of it: firewall, agent loop, bench, evaluation, checks, tests |
| **Held-out cases** | All six cases, his text ([inputs/heldout-cases-2026-12-19.txt](inputs/heldout-cases-2026-12-19.txt)) | None of the cases. It converted them into scenarios and added the bench files they needed, and he confirmed each conversion. The planned hash before reading did not happen, because he pasted the cases into the chat. |
| **The gate session at the review terminal** (2026-12-20) | All of it: he approved the tools and answered every request | Gave the commands in the chat. Afterwards, saved and checked the records, and wrote [evidence/runs/2026-12-20-manual-gate/show_session.py](evidence/runs/2026-12-20-manual-gate/show_session.py) |
| **The stranger run** (2026-12-20) | Found the tester, Omkar Salian, a friend, and shared his report | Wrote STRANGER-RUN.md from the report; checked its tables against the saved runs and reproduced its finding ([evidence/stranger-run/](evidence/stranger-run/README.md)); made the README changes it led to. The report itself was written by an AI coding agent (Claude Code) on Omkar's Mac, which ran the offline path at his direction; Omkar typed the answers at the review terminal |
| **Reviews and judgments:** the fix review, the review findings, the sign-off, ship / narrow / defer / stop | His | Re-checked the reviewer's evidence ([evidence/review/recheck.py](evidence/review/recheck.py)), wrote the tests and fixes for the findings he marked revise (v1.2) the scripts that re-checked v1.2 against the saved runs ([evidence/runs/2026-12-19-v1.2-recheck/](evidence/runs/2026-12-19-v1.2-recheck/README.md)), and the scripts that show v1.2's known limits and check that its code is unchanged ([evidence/known-limits/](evidence/known-limits/README.md)), and drafted the comparison (Memo A), each labelled as Claude Code's |
| **Documents** | FRICTIONAL.md; his parts of the audit note and the transfer reflection | The README, the packet's drafts, CLAUDE-CODE-LOG.md. In FRICTIONAL.md, only the title, the headings of entries 1, 5 and 6, the marked pointers under entries 1 and 5, and the label "(written on 2026-12-20)" on entries 2 and 3, added at his OK: "Yes, provided that is the actual date they were written" ([inputs/v13-signoff-2026-12-20.md](inputs/v13-signoff-2026-12-20.md); he pasted them on 2026-12-20 at 17:23 EST). Entry 1 is his round-1 answer F2, unchanged ([inputs/answers-round1-2026-12-15.md](inputs/answers-round1-2026-12-15.md), FP-CP05); entries 2 to 4, headings included, are his words of 2026-12-20, unchanged ([inputs/written-parts-2026-12-20.md](inputs/written-parts-2026-12-20.md)); entry 5 is his answer of that evening, in the reworded version he sent at 20:44 EST, unchanged ([inputs/v13-signoff-2026-12-20.md](inputs/v13-signoff-2026-12-20.md)); entry 6 is his words of 21:49 EST, unchanged ([inputs/regrade-answers-2026-12-20.md](inputs/regrade-answers-2026-12-20.md)). The pointers under entries 1 and 5 are Claude Code's, added at his request ("For Frictional entries 1 and 5, add pointers to the relevant existing evidence without inventing any records") and marked as such. Entry 7 is the text he pasted at 23:17 EST under his heading "Entry 7 draft", with his note "Use this if it reflects your actual reasoning", added unchanged; the pointers under entries 6 and 7 are Claude Code's, added at his request in the same message, and marked as such ([inputs/v15-request-2026-12-20.md](inputs/v15-request-2026-12-20.md)) |

## Code from outside

No code was copied from anywhere. Student-written versus external code: Claude Code wrote all of the code, Shreyash wrote none of it, and nothing in it is external.

## One decision revised after testing

**The decision:** how an approval is spent.
- **In v0,** spending was check-then-mark: look for a `used` file, then create it. This was kept on purpose, because Shreyash predicted a race there (D1).
- **The test that changed it:** `test_d2` failed, and the controlled failure showed two messages sent on one approval.
- **The revision:** the spend became an atomic, exclusive file creation (FP-CP09).

The full account is in [packet/audit-note.md](packet/audit-note.md#the-controlled-failure).

## Claude

- **Claude Code**, in the Claude desktop app, model `claude-opus-5-5`, on 2026-12-15, 2026-12-16, 2026-12-19 and 2026-12-20.
  - It wrote the code, tests and document drafts, and ran every command.
  - It asked Shreyash every question whose answer had to be his.
  - It did not see the held-out cases until he pasted them into the chat on 2026-12-19, after the firewall was frozen as v1. It did not change the firewall because of them. The later versions came from his choices: v1.1 from his R9 answer, and v1.2 from the review findings he marked revise.
- **The live model in the agent loop:** Claude Haiku through `claude -p --model haiku`. The replies report `claude-haiku-5-5`. Every raw reply is saved under `evidence/runs/*/model/`.
- **The code review:** a fresh Claude Code subagent on `claude-sonnet-5-5`, on 2026-12-19 from 21:39 to 21:45 EST, given a copy of the code, tests, policy and contract only. Its whole reply is in [evidence/review/2026-12-19-reviewer-reply.md](evidence/review/2026-12-19-reviewer-reply.md), and its 13 findings are judged by Shreyash in [packet/audit-note.md](packet/audit-note.md#the-reviewers-findings).

## The demo video

- **Shreyash:** the screen recording, his own take at 18:24 EST on 2026-12-20 with his own key presses, and the narration, in his own voice, recorded in Voice Memos.
- **Claude Code:** the narration scripts he read from, which he could change as he liked; the four animated scenes (`scenes.py`); the crops, zooms and captions (`build_footage.py`); and the assembly (`assemble.py`). Copies are in [evidence/demo-video/](evidence/demo-video/README.md).
- **Tools:** Brutalist's compiler and checks, from the instructor's public repository `nikbearbrown/brutalist.art` (commit `6a8380a`), used with the TA's OK; that repository has no license file, and nothing from it is copied into this folder. Manim Community Edition 0.20.1 (MIT License) and ffmpeg (LGPL/GPL), run on this Mac, not bundled.

## Licenses

- **The course repository:** the MIT License ([LICENSE](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/LICENSE) at the repository root). This folder is under the same license.
- **Python:** the PSF License, not bundled.
- **Nothing else** is included.

## Style

- **Python:** PEP 8 naming and layout as a target, **not checked by any linter**, since none is installed. On 2026-12-19, at v1.2, 122 lines ran past 100 characters, mostly long strings such as the system prompt and messages.
- **Documents:** plain Markdown. The past tense is used only for what ran.
