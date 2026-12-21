# CLAUDE.md — DayThread final project (for reviewers' coding agents)

Read this before working in `fall-2026/aditya-r/final-project/`. It is a project-specific guide for
a reviewer's Claude Code session. It does not replace the course repository's root `CLAUDE.md` /
`AGENTS.md`; the one conflict between them is explained under "Course rules" below.

## What this is

DayThread is Aditya Raj's INFO 7375 (Fall 2026) final project. It is an agentic check-in workflow
for a fictional home-care client:
- a bounded loop records and verifies a raw check-in;
- a fine-tuned DistilRoBERTa checker scores each client sentence, and deterministic rules can only
  suppress a flag;
- a human gate binds the coordinator's decision to the exact snapshot shown;
- a separate executor writes only a local, simulated receipt.

All data is synthetic, and nothing leaves the machine.

## Set it up

Follow the README's section **"For graders and AI coding agents: quick start"**, top to bottom. In short:
1. **Get the model archive.** The checker weights are not in Git. They are in a public Google Drive
   folder (anyone with the link, no sign-in):
   https://drive.google.com/drive/folders/1iVjM8PQUvkMwNdE6UNO9eHLZWK0Fo8Tz
   Download it with `uvx gdown "<folder URL>" -O ~/Downloads/daythread-drive/`. The files land in the
   subfolder `DayThread - INFO 7375 - Final Submission/`.
2. **Check the archive's SHA-256.** It must be
   `e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1`. Stop if it differs.
3. **Create the environment:** `uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt`.
4. **Install the model:** `.venv/bin/python -B scripts/model_package.py install "$ARCHIVE" --sha256 <hash>`,
   then `scripts/model_package.py verify`. Expect "OK: matches eval/FREEZE.json".
5. **Run the tests:** `.venv/bin/python -B -m unittest discover -s tests/<suite> -t .` for `acceptance`,
   `claude`, `unit` and `server`. Expect 19, 67, 28 and 8, all OK. `tests/supplementary` (3) is
   separate.
6. **Run the dashboard:** `./start.sh`, then http://127.0.0.1:8765. Coordinator actions are meant for a
   person in the browser; `packet/artifact.md` lists every click and its expected result.

## Do not

- **Run `eval.final run`.** The single held-out evaluation already ran on 2026-12-18. The script refuses
  a second run, and the held-out file is not in this folder.
- **Retrain or regenerate data unless asked.** `data.generate`, `eval.score` and `train.finetune`
  overwrite committed, frozen files (`eval/FREEZE.json`). Run them only in a scratch copy.
- **Change thresholds, rules or frozen files.**
- **Commit, push or upload.**

## Where the evidence is

| Question | Look at |
|---|---|
| The claims and their evidence | `packet/evidence.md` (claim-to-evidence graph, with residual gaps) |
| Held-out result (D4 pass, D6 fail) | `eval/results/final/REPORT.md`; README "Data, evaluation and what the numbers mean" |
| Where the loop, tools and gate live in code | README table "Where each agentic part lives"; `packet/action-surface-map.md` |
| Controlled failure and recovery | `packet/audit-note.md` 9.3a; `runs/demo/controlled-failure-20261218/EVIDENCE.md` |
| Independent review (R2) and its remediation | `runs/review/R2-20261220/` |
| Each check that was run | `VERIFICATION.md` (V-01 to V-21) |
| Who did what (human vs Claude) | `CONTRIBUTIONS.md`, `SOURCES.md`, `FRICTIONAL.md` (its header separates the entry types) |
| Stranger run | `STRANGER-RUN.md` and `runs/stranger-run/2026-12-19/` |
| Demo recording (not in Git) | README "Demo recording": Drive link and SHA-256 |
| Decision and sign-off | `packet/transfer-reflection.md` 10.4 (NARROW); `packet/audit-note.md` 9.6 |

## Known limitations (stated in the documents, not hidden)

- **D6:** the workflow failed it. 16 of 20 positives reached review, against 17 required. Two flagged
  sentences could not be routed to a concern type.
- **The loop:** a fixed pipeline. It never chooses a tool at run time and does no memory lookup
  (R2-02).
- **Day 2 retrieval** of a Day 1 observation was not built (R2-03; evidence C14).
- **The held-out set:** 40 rows from the same model family as the training data. D4's FPR sits
  exactly at the limit.
- **The demo recording** runs 5:44.5, over the brief's 5:00 limit. Aditya chose to submit it as
  recorded.
- **The stranger run's install** was done by a Claude Code session on a warm cache. No by-hand
  install on a clean machine has been done.

## Course rules

The root `AGENTS.md` says course content is Python-only, and `scripts/validate_course.py` therefore
lists the dashboard's 32 TypeScript/JavaScript files. This folder is a final project, and the
final-project brief allows "any programming language". The conflict and a Python-only fallback are
written up in `docs/validator-conflict.md`. The validator was not modified or bypassed.
