# artifact

*Compiled by Claude on 2026-12-20.*

**The working system is this folder** (`fall-2026/siddi-k/final-project/`): Python 3, standard library only, with
OpenSSH `ssh-keygen` for signatures and the Claude Code CLI for live runs.

- **How to run it, with exact commands and the toolchain:** [README.md](../README.md "expects: ## Language and toolchain").
- **Where the loop, tools, memory, stop condition and human gate live:**
  [README.md](../README.md "expects: ## Where each agentic part lives").
- **The tests:** `python -m unittest discover -s tests -v`. The inventory of every test and when it was added is in
  [CONTRACT.md](../CONTRACT.md "expects: ## Test inventory").
- **A fresh copy of the folder alone runs:** an export of `c52751e7`, outside the repository, passed the suite and
  reproduced the development replay
  ([evidence 32](../evidence/implementation/32-fresh-export-c52751e7.txt "expects: Ran 162 tests")).

| Folder | What is in it |
|---|---|
| `js4/` | the watch run (S0–S9), the permission policy, memory and the versioned store |
| `js5/` | the gate: proposal, signing, checks, release, reconsidering deferred postings, earlier decisions, evaluation |
| `check/` | the independent check |
| `tests/` | the contract tests, the JS5 baseline, and the tests added for each fix |
| `config/`, `prompts/`, `data/` | budgets, filter, gate and board settings; the judge prompt; the persona and collections |
| `eval/` | the frozen development and held-out sets |
| `runs/`, `state/`, `notes/` | each run's evidence; memory and notes with their versions |
| `evidence/` | approvals, the controlled failure, the review, the evaluations, the implementation log |
| `inherited/` | JS3–JS5 records the code cites, copied with provenance |
| `packet/` | these ten documents |

Next: [audit-note.md](audit-note.md "expects: # Audit note").
