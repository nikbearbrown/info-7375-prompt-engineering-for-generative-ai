# Data boundary

*Packet document 2 of 10 (Chapter 15). The data inventory. Drafted by Claude Code on 2026-12-18 from the code, [CONTRACT.md](../CONTRACT.md) and [EVALUATION-DESIGN.md](../evaluation/EVALUATION-DESIGN.md). Classes are Chapter 15's: **public**, **synthetic**, **internal**, **personal**, **unknown**. Retention for local copies is my decision; the entries that are not decided yet are listed at the end.*

## Inventory

| # | Data | Class | Where it comes from | Where it is stored | Retention and deletion |
|---|---|---|---|---|---|
| D1 | JS5's saved listings of 2026-12-12 (Anthropic 718 postings, OpenAI 904) | **public** | JS5's allow-listed GETs | The JS5 folder of this repository, read in place and pinned by SHA-256 ([build_pool.py](../evaluation/build_pool.py)) | Kept as course evidence; never changed by this project |
| D2 | The 76 saved postings in [fixtures/listings/](../fixtures/listings/) | **public** | Copied from D1; every one is among the 1,090 postings excluded from the evaluation pool ([fixtures/MANIFEST.json](../fixtures/MANIFEST.json)) | The repository | Kept as course evidence |
| D3 | Live responses: `runs/<run-id>/` and `liveness/<check-id>/` | **public** | HTTPS GETs to the two board hosts ([policy.py](../policy.py), [liveness.py](../liveness.py)) | The repository, create-only with SHA-256 | **None exist yet:** nothing has run live |
| D4 | Records derived from D2 or D3: proposals, cards, the gate log, run timelines; offline copies under `simulated/` | **public** (derived) | [agent.py](../agent.py), [review_card.py](../review_card.py), [gate.py](../gate.py) | The repository folder that produced them | Create-only; never overwritten or deleted ([N10](../CONTRACT.md)) |
| D5 | My decisions, revocations and pause records, and the approver list ([config/approvers.json](../config/approvers.json)) | **personal** (mine): my name and my reasons | The review page and [pause.py](../pause.py) | The repository | Create-only ([N10](../CONTRACT.md)). I publish them by my own choice |
| D6 | Priya Nair's résumé ([persona/](../persona/)) and her assumed work authorization ([C1.4](../CONTRACT.md)) | **synthetic** | A fictional persona carried over from JS2–JS5 | The repository | Kept |
| D7 | The filtering rules ([rules/](../rules/)) | **internal** (project configuration, published) | JS3 v1.2, copied and pinned ([REUSE-MAP.md](../REUSE-MAP.md)) | The repository | Kept |
| D8 | The evaluation pool, the blind case files and the development labels | **public** posting text; the labels are **internal** | [build_pool.py](../evaluation/build_pool.py), [draw_sample.py](../evaluation/draw_sample.py), [label.py](../evaluation/label.py) | The repository (`evaluation/dev/`, `evaluation/heldout/blind_cases.json`) | Kept as course evidence |
| D9 | The held-out labels, both key maps and the held-out rewording variants | **internal** | [draw_sample.py](../evaluation/draw_sample.py), [label.py](../evaluation/label.py), and my own variants | `~/info7375-final-sealed/`, **outside the repository**; only their SHA-256 is committed until unsealing ([§3.3](../evaluation/EVALUATION-DESIGN.md)) | Committed at unsealing, after the tuning commits. Never in a commit, the zip or a file scan before then |
| D10 | JS2–JS5 historical files read by the evaluation and the failure cases, including my JS5 labels | **public** postings; my labels are **internal** | The JS2–JS5 folders | Read in place, pinned by SHA-256 | Kept; never changed by this project |
| D11 | Test data and the D1 fixture | **synthetic**, labeled SYNTHETIC | Written for the tests | `tests/`, [evaluation/fixtures/](../evaluation/fixtures/) | Kept |
| D12 | Evaluation results | **public** (derived) | [evaluate.py](../evaluation/evaluate.py), [failure_cases.py](../evaluation/failure_cases.py), [rewording.py](../evaluation/rewording.py) | [evaluation/results/](../evaluation/results/), create-only | Kept; held-out results are written once |
| D13 | Claude Code development sessions and their memory files | **personal** (my conversations) | Claude Code in VS Code | My machine (`~/.claude/projects/…`), and processed by Anthropic as the model provider | Not decided (see below) |
| D14 | ChatGPT sessions used to prepare label suggestions | **public** posting text and **synthetic** persona details | My use of ChatGPT | My ChatGPT account, processed by OpenAI under its terms (*listed*: I cannot inspect that copy) | Not decided (see below) |
| D15 | Scratch copies made by Claude Code during checks (synthetic projects, wrong-version copies, browser profiles; on 2026-12-19 also the preflight clone in `/tmp/fp-preflight` and the demo copies in `/tmp/fp-demo`) | **public** or **synthetic** | Claude Code's scratch folder and `/tmp` | My machine, temporary; the `/tmp` copies are deleted after use | Not decided (see below) |
| D16 | The demo recording | **public** once published | My screen recording | My machine; kept out of GitHub (link, filename and SHA-256 in the README) | Not made yet |
| D17 | My real résumé, contacts and job-search tracker | **personal** | Mine | My machine only, outside the repository | **Excluded:** never read by the system and never committed |
| D18 | Backups of my machine | **unknown** | — | **unknown** | **unknown**: not checked whether backups contain D9 or D13–D15 |

## What is excluded, and how that is checked

- **No real personal data in the folder.** A scan of the project folder for my e-mail address, my home-directory path and my machine's user name finds none (run on 2026-12-18 and 2026-12-19). [evidence.md](evidence.md) gives the command's form; the terms themselves are not written in the repository, because writing them would publish them.
- **No request outside the allow-list.** Only `boards-api.greenhouse.io` and `api.ashbyhq.com`, by GET, without redirects ([policy.py](../policy.py)). The tests run with sockets blocked ([tests/netguard/](../tests/netguard/)).
- **No data sent to a model by the system.** The agent, the gate and the evaluation call no model API ([N3](../CONTRACT.md); the static test in [tests/test_gate_regressions.py](../tests/test_gate_regressions.py) checks the code). D13 and D14 are development tools I used, not parts of the system.
- **Not checked:** personal names inside posting text. It is listed under "Not checked" in the sign-off.

## How this constrains the action map

Every write in [action-surface-map.md](action-surface-map.md) goes to a store listed here. Anything that leaves my machine is one of: an allow-listed GET (D3), a Git push I run myself, or a development session (D13, D14).

## Decisions still mine

Retention and deletion for D13, D14 and D15 after the course.
