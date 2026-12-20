# Data boundary — Job-Search Agent 5

*Packet document 2 of 10 (Chapter 15). This is the **authoritative data inventory**. [REGISTER.md](../REGISTER.md) summarizes it and must not contradict it. Drafted by Claude Code on 2026-12-10. Classifications use Chapter 15's classes (**public**, **synthetic**, **internal**, **personal**, **unknown**), applied honestly, never as the label most likely to pass. Retention and deletion entries record my decisions of 2026-12-12. **Records I control** are distinguished from **records held by others** (the model provider, Canvas, GitHub clones), whose retention I cannot verify.*

**Verb ladder (Chapter 14):**
- **verified:** I inspected the store myself.
- **listed:** the copy exists, but I cannot inspect or control it.
- **unknown:** I do not know whether a copy exists.

## Inventory

| # | Data | Class | Provenance | Where it is stored | Who can access it | Retention (clock starts) | Deletion: how, and checked? |
|---|---|---|---|---|---|---|---|
| D1 | Raw job-board listings (Anthropic on Greenhouse, OpenAI on Ashby), JS4 and the fresh JS5 run | **public** | Allow-listed HTTPS GETs ([policy.py](../../js2-loop-tools-diff/policy.py), [pins.py](../../js4-plan-evidence-memory/pins.py)); every request in `trace.jsonl` | The repository's `runs/` folders, pushed to the **public** course repository on GitHub | Anyone | Kept as course evidence (from the fetch) | **It cannot be fully deleted.** Removing it would mean rewriting the shared course history, and clones and forks would remain. *listed* |
| D2 | Data derived from D1: memory, claims, notes, proposals, the evaluation results, the shortlist | **public** (derived) | The agent's steps, each output carrying its source's sha256 | The repository (`memory/`, `proposals/`, `shortlist/`, `evaluation/`, `checks/`) | Anyone, once pushed | As D1 | As D1. Versions are create-only and never deleted, by design ([APPROVAL.md §3](../APPROVAL.md)) |
| D3 | My approval and revocation records, and my sign-off | **personal (mine)**: my name and my decisions | The command I run, `approve.py`; my signature | The repository (`approvals/`, `SIGNOFF.md`) | Anyone, once pushed | Kept as course evidence | As D1. **I publish this by my own choice** |
| D4 | JS2's saved 2026-11-10 listings and state | **public** | JS2 ([README.md](../../js2-loop-tools-diff/README.md)) | The repository, read in place, pinned by sha256 | Anyone | As D1 | As D1 |
| D5 | Priya Nair's résumé | **synthetic** | JS2's fictional persona (`priya-nair.resume.example.json`, pinned by JS4) | The repository | Anyone | As D1 | As D1 |
| D6 | Priya's assumed work authorization (F-1 OPT) | **synthetic** | My assumption, written in [APPROVAL.md §4](../APPROVAL.md) | The repository | Anyone | As D1 | As D1 |
| D7 | Constructed evaluation cases and test fixtures | **synthetic** | Written for tests, each labeled SYNTHETIC | The repository (`evaluation/`, `tests/`) | Anyone | As D1 | As D1 |
| D8 | **My real résumé, contacts and job-search tracker** | **personal** | Mine | **My machine only, outside the repository** | Me | My own choice | **Excluded:** never read by the agent and never committed. The final audit searches the repository for it |
| D9 | Claude Code development sessions (this project's conversations) | **personal** (my conversations) | Claude Code in VS Code | My machine (`~/.claude/projects/…`), and **processed by Anthropic** as the model provider | Me; the provider under its terms | **Local copies I control:** kept through the course, then reviewed; project-specific copies no longer needed are deleted by **2026-12-31** | **Local:** `rm` on each project-specific path I list at the review, then `ls` on each path to confirm it is gone (*verified* only once done; nothing deleted yet). **Provider side:** Claude's own storage and retention, under its policies. *listed*, **not verified** and not mine to delete |
| D10 | Claude Code's memory files about this project | **personal** | Claude Code | My machine (`~/.claude/projects/…/memory/`) | Me | As D9 | As D9 |
| D11 | The final independent review session | **public** input (the packet and code); the response is **internal** | One fresh Claude session ([plan.md](plan.md), step G12) | **Committed:** the reviewer's **genuine response, verbatim**, with its date and model, and its cost if the session reports one. Never a summary presented as the response. **Not committed:** the raw session log, kept in a git-ignored `review/local-only/` | Response: anyone, once pushed. Raw log: me | As D9 | Raw log: as D9. Provider side: *listed*, not verified |
| D12 | Scratch copies made during the build and demonstrations | **public** (derived) | Claude Code's scratch folder (`/private/tmp/claude-501/…`; about 194 MB on 2026-12-10, mostly copies of D1) | My machine, temporary | Me | Created during work | **Deleted by 2026-12-31**, after the minimum evidence the assignment needs is preserved in the repository: `rm -r` on the project's scratch folder, then `ls` on the path to confirm it is gone. **Nothing deleted yet.** Until then, whether the operating system cleans it is *unknown* |
| D13 | Earlier local-only session logs: JS3's `mcp/transcripts/local-only/` and JS4's `review/local-only/` | **personal** (session logs) | JS3 and JS4 | My machine, git-ignored | Me | As D9 | As D9 |
| D14 | Canvas submission zips (`Saraf_Yash_INFO7375_JS*.zip`) | **public** (derived) | `git archive` | My machine, and Canvas | Me; course staff | Canvas: under the university's retention, *listed* | Local: `rm`. Canvas: not mine to delete |
| D15 | Backups of my machine (for example Time Machine) | **unknown** | — | **unknown** | — | — | **unknown.** I have not checked whether backups contain D8–D13 |

## What is excluded, and how that is checked

- **No personal data of other people.**
  - A scan of the 1,551 saved JS4 Day 2 postings found **no email addresses and no phone numbers**.
  - The only "contact" wording is the employers' boilerplate ("recruiters will never ask for money…").
  - Anthropic's `ai_disclaimer` and `ai_opt_out_request_url` fields are empty, and `data_compliance` concerns applicants, not readers.
  - **Not checked:** personal names inside free-text descriptions. That goes in the sign-off as "Not checked".
- **No real résumé, contacts, tracker or private transcript in the repository.** The final audit searches for them (as in JS4's audit).
- **No data from outside the allow-list:** only `boards-api.greenhouse.io` and `api.ashbyhq.com`, by GET, on the exact paths in [pins.py](../../js4-plan-evidence-memory/pins.py).
- **No data sent to a model during a run.** JS5's agent calls no model, as JS4's did not (JS4 test `test_no_step_calls_a_model_or_reaches_another_host`). JS1 did send public postings and the fictional résumé to Claude ([CONTRACT.md §3](../../js1-contract-and-watch/CONTRACT.md)). That was JS1's design, not JS5's.

## How this constrains the action map

Every write in [action-surface-map.md](action-surface-map.md) goes to a store listed here. Anything sent outside my machine is exactly one of:
- an allow-listed GET (D1);
- a git push I run myself (D1–D7, D11);
- a Claude session (D9, D11).
