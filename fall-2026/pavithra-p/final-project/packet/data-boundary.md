# data-boundary

Written 2026-12-17, before any DryRun code. Drafted by Claude Code from the plan and the files as they exist. Labels follow the brief's five classes (public, synthetic, internal, personal, unknown); the policy applied is the course privacy rule: my real data, résumé, contacts and transcripts stay on my machine.

## Every source and file

| Source or file | Class | Where it comes from | Who reads it | Goes outside my Mac? | Kept | Deleted by |
|---|---|---|---|---|---|---|
| `fixtures/*.json` (3 mock folder specs) | synthetic | written by Claude Code, 2026-12-17 | DryRun, me | in the repo (GitHub) | in git | not deleted |
| `work/<fixture>-<id>/` (built workspaces) | synthetic | built from the specs at run time | DryRun, the sandbox, the model (as a listing) | the listing goes to the model (below) | until cleaned | `python3 -m dryrun clean` |
| `cases/*.json`, `cases/SCORING.md` | synthetic | written by Claude Code, labels reviewed by me | DryRun, me, reviewers | in the repo | in git | not deleted |
| Prompt sent to the model (request + workspace listing + protected paths) | synthetic | built by `dryrun/loop.py` | Claude (through the Claude Code CLI, my NEU account) or Ollama (local) | **yes, to Anthropic** for Claude; no for Ollama | in `state/dryrun.sqlite` (*corrected 2026-12-19:* only the prompt's SHA-256 is kept there; the text is not saved) | `clean` |
| Model replies | synthetic (model output about synthetic files) | Claude or Ollama | DryRun | stored locally | `state/` | `clean` |
| Sandbox copies and after-copies | synthetic | copied from a workspace | the container, `apply`, the verifier | no (`--network none`) | `state/sandboxes/` | `clean` |
| Backups before apply | synthetic | copied from the real workspace | rollback | no | `state/backups/` | `clean` |
| Review screens and decisions | internal (my decisions about synthetic files) | `dryrun review` at my terminal | the gate, the audit | no | `state/dryrun.sqlite`; chosen ones copied to `evidence/` | `clean` (state); evidence stays in git |
| `evidence/` (commands and outputs I chose to keep) | synthetic + internal | runs | reviewers | in the repo | in git | not deleted |
| `evidence/attempts/` (export of every attempt, decision and apply, A34) | synthetic + internal | `scripts/export_attempts.py` from `state/dryrun.sqlite`, with `<project>` and `<home>` in place of folder paths | reviewers | in the repo | in git | not deleted |
| `evidence/background/` (October Claude reply, mtime test) | internal | my pitch folder | reviewers | in the repo (already posted with the pitch) | in git | not deleted |
| `GATE.md`, `PLAN.md`, `packet/`, `review/` | internal | me, Claude Code, two reviewers | reviewers | in the repo | in git | not deleted |
| My name in documents | personal | me | reviewers | in the repo (required for the course) | in git | — |
| *Added 2026-12-17:* plan review kit (`PLAN.md` v0.1 + A1–A12, `GATE.md`, cases, fixtures, `SCORING.md`, the brief, Chapter 15) | internal + synthetic | built by Claude Code for review 2 | ChatGPT | **yes, to OpenAI** (I uploaded it) | the plan copy in `review/` | not deleted |
| *Added 2026-12-17:* review 1 (a fresh Claude Code subagent) | internal | `PLAN.md` v0.1 and `GATE.md` | Claude | **yes, to Anthropic** (within my Claude Code session) | `review/review-1-claude.md` | not deleted |
| *Added 2026-12-17:* L4 live check (`evidence/05-hook-live-check.md`): the request, the synthetic `logs/` listing Claude read, the hook's messages | synthetic | one `claude -p` session in a built workspace | Claude | **yes, to Anthropic** | redacted events in `evidence/05-hook-live/` | not deleted |
| *Added 2026-12-17:* raw stream of that session | internal (holds my local paths and session settings) | the Claude Code CLI | me | no | outside the repo: `Prompt eng/final-project-local-evidence/` | by me, after grading |
| *Added 2026-12-20:* review 3 (a fresh Claude Code subagent reading the whole project, 2026-12-19) | internal | the project folder | Claude | **yes, to Anthropic** (within my Claude Code session) | `review/review-3-strict.md` | not deleted |
| *Added 2026-12-20:* reviews 4 and 5 (ChatGPT, 2026-12-19): a zip of this folder (no `.git`, `state/` or `work/`) and a strict-TA prompt with the rubric and my past TA remarks | internal + personal (my past TA remarks) | me | ChatGPT | **yes, to OpenAI** (I uploaded it) | `review/review-4-chatgpt.md`, `review/review-5-chatgpt.md` | not deleted |
| *Added 2026-12-20:* the stranger run: Ashwin's report and his own notes (his name, Mac model, macOS, Python and Docker versions) | personal (Ashwin's), with his consent | Ashwin | reviewers | in the repo | `evidence/stranger-run/` | by me, if he asks (see below) |
| *Added 2026-12-20:* the demo recording `Prasad_Pavithra_DryRun_demo.mp4`: my voice, my name, and my Mac username in the paths shown on screen; the files shown are synthetic | personal (mine) | me | reviewers; Codex listened to it once (SOURCES.md) | **yes**: Google Drive (anyone with the link), the Canvas zip, and OpenAI through Codex | not in git (the brief says keep MP4s out of GitHub) | by me, after grading |

## Excluded

- Any real folder on my Mac. DryRun refuses a workspace it did not build and register (PLAN.md A17; `tests/test_gate_contract.py::Gate1Design`).
- My résumé, contacts, transcripts of this chat. Nothing in the repo comes from them.
- `work/` and `state/` are listed in `.gitignore`, so built workspaces, prompts, replies and backups are not posted.

## What leaves the machine

Only the prompt for a live Claude run: a request I wrote, the file names and ages of a synthetic workspace, and the protected-path list. Anthropic's handling of it is outside this project; nothing personal is in it. Ollama runs locally. The sandbox has no network.

*Corrected 2026-12-17 during the checklist audit:* the paragraph above is not the whole list. Also sent out:
- the plan review kit, to OpenAI through ChatGPT;
- review 1's reading of the plan, to Anthropic;
- the L4 live check session, to Anthropic.

These are the rows marked "Added" in the table. None of them contained personal data beyond my name in the documents.

*Corrected 2026-12-20 (strict check before submission):* that list and that sentence are incomplete. Also sent out: review 3, to Anthropic; reviews 4 and 5, to OpenAI, with my past TA remarks (personal); the demo recording, to Google Drive and to OpenAI through Codex, with my voice and my Mac username on screen. The stranger-run files hold Ashwin's personal details. And "a request I wrote" above is wrong: Claude Code wrote the case requests; I reviewed their labels (cases row).

## Other people's data, consent, and how to contest a result

- Whose: one other person's. Ashwin Sunil Thankachan's name, Mac model and software versions, and what he saw, in `evidence/stranger-run/` and STRANGER-RUN.md.
- Consent: in his own notes he answered "OK to name me and quote these notes in STRANGER-RUN.md: Yes" ([his notes](../evidence/stranger-run/ashwin-notes-2026-12-20.md)).
- Contest: he can ask me to correct or remove his files. I would do it in a new commit and say so in STRANGER-RUN.md; the earlier commits stay in git history, which I cannot promise to erase from the course repository.
- A DryRun result: the person whose folder would change contests it at the gate by typing refuse or defer, or by sending a corrected command with `revise`. Nothing is applied without their approve. After an apply, the backup stays in `state/backups/` until `clean` runs, and every decision is recorded with the fingerprint of the screen it was made on (exported in `evidence/attempts/`).

Links: [brief](brief.md) (who is affected), [action-surface-map](action-surface-map.md), [gates](gates.md), [.gitignore](../.gitignore), [evidence/05](../evidence/05-hook-live-check.md), [STRANGER-RUN.md](../STRANGER-RUN.md)
