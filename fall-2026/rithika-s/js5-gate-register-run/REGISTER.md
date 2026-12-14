# REGISTER.md: AI-use register for Job-Search Agent 5

Drafted by Claude (claude.ai, 2026-12-13) from the files in this folder; the data inventory below is
generated from the files that exist, and the allow-list is read from `agent/policy.py`. Reviewed,
corrected where needed, and committed by Rithika Sankar Rajeswari, who owns this register.

## 1. Data

Labels follow the course policy: **public** (published by the source without login), **synthetic**
(made up or edited by me), **personal** (about a real, identifiable person).

| Source or file | Label | What it is |
|---|---|---|
| `config/boards.json` | none (configuration) | rules and settings, no data about anyone |
| `config/boards_demo_3.json` | none (configuration) | rules and settings, no data about anyone |
| `config/boards_openai.json` | none (configuration) | rules and settings, no data about anyone |
| `config/budgets.json` | none (configuration) | rules and settings, no data about anyone |
| `config/filter-v1.0.json` | none (configuration) | rules and settings, no data about anyone |
| `config/filter-v1.1-t3.json` | none (configuration) | rules and settings, no data about anyone |
| `config/filter-v1.1.json` | none (configuration) | rules and settings, no data about anyone |
| `config/gate.json` | none (configuration) | rules and settings, no data about anyone |
| `config/injection_patterns.json` | none (configuration) | rules and settings, no data about anyone |
| `config/js4_budgets.json` | none (configuration) | rules and settings, no data about anyone |
| `config/owners.json` | personal (minimal) | my course handle rithika-s as the only approver |
| `data/profile.example.yml` | synthetic | fictional persona Priya Nair (copied from rithika-sr/the-reallocation-engine) |
| `data/resume.example.json` | synthetic | fictional persona Priya Nair (copied from rithika-sr/the-reallocation-engine) |
| `data/seeded_demo/README.md` | synthetic | seeded demo input carried from JS4 |
| `data/seeded_demo/day2/databricks.json` | synthetic | seeded demo input carried from JS4 |
| `data/seeded_demo/day2/openai.json` | synthetic | seeded demo input carried from JS4 |
| `data/seeded_demo/day2/scaleai.json` | synthetic | seeded demo input carried from JS4 |
| `data/target.example.json` | synthetic | fictional persona Priya Nair (copied from rithika-sr/the-reallocation-engine) |
| `eval/EVAL_SET.json` | public + my judgment | real posting ids/titles plus my expected outcomes and fit labels |
| `evidence/js5/controlled-failure/raw/20261206T213058Z-SIMULATED-A-boston_scaleai.json` | synthetic | edited copy of a public posting file, made for the controlled failure |
| `evidence/js5/controlled-failure/raw/20261206T213058Z-SIMULATED-B-boston-nosponsor_scaleai.json` | synthetic | edited copy of a public posting file, made for the controlled failure |
| `out/diff/` (1 files) | public (derived) | agent memory and run records computed from public raw files |
| `out/raw/20261110T183029Z_databricks_a1.json` | public | unauthenticated public job-board API response (Greenhouse or Ashby) |
| `out/raw/20261110T183029Z_openai_a1.json` | public | unauthenticated public job-board API response (Greenhouse or Ashby) |
| `out/raw/20261110T183029Z_scaleai_a1.json` | public | unauthenticated public job-board API response (Greenhouse or Ashby) |
| `out/raw/20261206T213058Z-live_scaleai.json` | public | unauthenticated public job-board API response (Greenhouse or Ashby) |
| `out/raw/20261208T161424Z_openai_a1.json` | public | unauthenticated public job-board API response (Greenhouse or Ashby) |
| `out/runs/20261206T212847Z-seeded/` (4 files) | public (derived) | agent memory and run records computed from public raw files |
| `out/runs/20261206T213058Z-live/` (4 files) | public (derived) | agent memory and run records computed from public raw files |
| `out/runs/20261208T161424Z/` (4 files) | public (derived) | agent memory and run records computed from public raw files |
| `out/state/` (3 files) | public (derived) | agent memory and run records computed from public raw files |
| `out/state/history/` (3 files) | public (derived) | agent memory and run records computed from public raw files |
| My real resume, contacts, tracker | personal | **never in this repo**; stays on my machine only |
| Claude and Claude Code conversation transcripts | personal | **never in this repo**; only short quoted outputs, dated, appear in evidence |
| `~/.claude/settings.json` | personal (config) | on my machine only, not in the repo |

**Where it is stored.** Everything in the table that is in this folder is in the course GitHub repo
(`nikbearbrown/info-7375-prompt-engineering-for-generative-ai`, folder
`fall-2026/rithika-s/js5-gate-register-run/`) and in my local clone. The zip submitted to Canvas
holds the same files.

**How long it is kept.** Until course grades are final (term end, December 2026). Public raw files
may be kept after that as course evidence; they contain no personal data.

**How it is deleted.** Locally: delete the folder. In the repo: `git rm` and a pull request to the
instructor. Honest limit: a commit removes a file from the current tree, not from git history; full
removal would need the repo owner to rewrite history. That is acceptable only because nothing
personal beyond my course handle was ever committed.

## 2. Owners, pause, and the never-list

- **Who decides what the agent may do:** Rithika (owner and only approver, `config/owners.json`).
  Changes to rules go through commits to `APPROVAL.md`, `config/gate.json` and this file.
- **Who can pause it:** Rithika, by creating `config/PAUSE`. The gate then refuses every approval
  (predicate 5; test T5 for the gate; `evidence/js5/pause-check-verifier.txt` for the independent verifier, re-run 2026-12-13 after audit finding 6). The instructor or a TA can ask me to pause; they cannot pause my local
  runs themselves.
- **Escalations go to:** the candidate (Priya, fictional), as recorded in `config/owners.json`. In
  practice this means the run stops and the decision waits for a person.

**The agent may never:**

1. Apply to a job, email, message, or log in anywhere. No code in this folder can do any of these;
   the only network calls are unauthenticated GETs to the allow-listed hosts.
2. Fetch from a host outside the allow-list. Allow-listed hosts in `agent/policy.py`:
   `api.ashbyhq.com`, `boards-api.greenhouse.io`.
3. Send any draft it writes. Nothing is sent without me; JS5 writes no outreach drafts at all.
4. Store another person's data, or my real resume.
5. Count an approval that is not bound to the exact proposal fingerprint (`APPROVAL.md`, predicate 2).

## 3. People

| Person | How their data touches the project | Consent | How they could contest a result |
|---|---|---|---|
| Priya Nair | profile and resume drive every rule | **None, and none needed: she is fictional.** A simulated person is not consent, so no result here is claimed for a real candidate | n/a; a real candidate would need their own consent and a sensitive-data review first (see the deferral case) |
| Rithika (me) | course handle in `config/owners.json`; my judgments in `eval/EVAL_SET.json` | mine, by submitting | I am the approver; every decision is a file with my name and reason |
| Employers' recruiters / hiring teams | only through public posting text; no names are extracted or stored by my code | not asked; the postings are public | they could ask me to remove a posting's raw file; a refusal or escalation never reaches them, because the agent contacts no one |
| Reviewers (Claude) | none of their data | n/a | n/a |

## 4. Deferral: when the responsible output is "stop and ask a person"

**Real case, Dec 6 board:** all 7 postings the filter kept are in US cities other than Boston and are
not remote. Priya's profile says Boston, MA, open to remote, and says nothing about relocating. Moving
is her decision, not the agent's and not mine, so G2 returns ESCALATE and the gate cannot approve any
of them (`evidence/js5/eval-run-20261213T214544Z.txt`: 7 ESCALATE at stage prescreen). The agent stops and asks.

**Second case (policy, not run):** if this agent were ever run on a real person's resume, the run
must stop before any fetch for a sensitive-data review by that person and the instructor. That
review has not happened, so no real-person run exists.
