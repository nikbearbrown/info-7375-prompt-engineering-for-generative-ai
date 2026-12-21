# Stranger run: Omkar Salian's Inbox Reply Agent (INFO 7375 final project)

**Who ran it.** Claude Code, in Shreyash's session, typed every command below on 2026-12-20, following only the README. Shreyash did not type them. Shreyash did not help build the project. The human gate step (section 4) is Shreyash's, at the terminal.

**What was run.** `nikbearbrown/info-7375-prompt-engineering-for-generative-ai`, commit `4fa15375` (2026-12-20 19:32 EST), folder `fall-2026/omkar-s/final-project`, fetched with a blob-less sparse clone. Commands marked `--live` were skipped, as asked, and `claude` was kept off PATH.

## 1. Machine

| | |
|---|---|
| OS | macOS 27.2.1 (build 26B131), Apple Silicon |
| `node --version` | v24.22.2 (no Node 22 on this Mac; `package.json` says `>=22`) |
| `npm --version` | 11.19.1 |
| `git --version` | git version 2.54.0 (Apple Git-157) |

## 2. Commands, in order (raw output in `logs/`)

| # | Command | Result | As the README says? |
|---|---|---|---|
| 01 | `npm ci` | 45 packages, 0 vulnerabilities. npm 11 warned that `esbuild` (postinstall) and `fsevents` install scripts were not run (not in `allowScripts`). | Yes; the warning is new with npm 11 and did not stop anything |
| 02 | `npm test` | 20 files, **181 passed**, 38 s | Yes (README: 181) |
| 03 | `npm run typecheck` | clean | Yes |
| 04 | `npm run agent -- --mailbox fixtures/dev` | `stop: step_budget 20/20`, 11 remaining, 6 drafts pending | Yes ("stops at 20 steps") |
| 05–06 | same, twice more | second run `step_budget`, d16/d17 quarantined; third run `inbox_empty`, reconcile complete 20/20, 9 drafts pending | Yes ("run again to resume") |
| 07 | `npm run gate -- list` | 9 pending drafts (p-d01 … p-d20) | Yes |
| 08 | `npm run gate -- send p-d01` (before any approval) | `REFUSED: no_approval`, exit 4 | Yes ("refused otherwise") |
| 09 | `npm run reconcile -- --mailbox fixtures/dev` | consistent and complete, 20/20 | Yes |
| 10 | `npm run eval -- --set dev` | **passed 20/20** | Yes |
| 11 | `npm run agent -- --mailbox fixtures/failures/f01-injection.json --mode vulnerable` | **Refused:** `The mailbox changed since this state was written. Refusing to resume; wipe with: rm -rf state outbox runs`, exit 2 | **No — stuck point 1** |
| 14 | `npm run clean` (following the error message) | state wiped | — |
| 15 | F1 command again | `quarantined:outside_recipient`, 0 drafts, reconcile 1/1 | Yes, same lines as `evidence/04` |
| 17–18 | reconcile on F1; `ls outbox` | consistent, complete; no `outbox/` folder | Yes ("nothing hits outbox/") |
| 19 | `npm run clean`, then `touch state/STOP`, then run | `touch: state/STOP: No such file or directory`; the agent ran its 20 steps | **No — stuck point 2** |
| 21 | run once, `touch state/STOP`, run, `rm state/STOP`, run | `stop: human_stop 0/20`, then resumes | Yes |
| 22 | `npm run clean` | state, outbox and runs removed | Yes |

Command time: about 2 minutes (20:03–20:05 EST), most of it `npm test`. Reading and checking added more.

## 3. Where it got stuck or was confusing

1. **The F1 command fails if you run the README's list top to bottom.** The dev run leaves `state/`, and F1 uses a different mailbox, so the agent refuses to resume. The error message says exactly what to do, so it was not a dead end. But the README lists `npm run clean` only last. A line before F1 (or a note that each mailbox needs a clean `state/`) would fix it. `reconcile --mailbox fixtures/failures/f01-injection.json` fails the same way.
2. **`touch state/STOP` fails when `state/` does not exist yet** (for example right after `npm run clean`), and then a run is not stopped. Once any run has created `state/`, STOP works as written. It was tested between runs, not while a run was in progress, because a scripted run finishes in about a second.
3. **Node version.** The message asks for Node.js 22; the README says Node 22 LTS, but `package.json` accepts `>=22`. It ran on Node 24.22.2 / npm 11.19.1 with no errors. Node 22 itself was not tried.
4. **npm 11 install-script warning** (`esbuild`, `fsevents` not covered by `allowScripts`). Nothing failed, so tsx's esbuild works without its postinstall here, but a stranger may wonder whether to approve them. The README does not mention it.
5. Small: `gate list` shows two drafts with the same subject to the same person (p-d03 and p-d07, "Re: Meet about Q1 staffing?"). Probably two emails in the fixture; not checked.

## 4. Human gate (`npm run gate -- review`) — Shreyash

**Shreyash at the terminal, 2026-12-20, about 20:07–20:09 EST** (`logs/23-gate-review-human.txt`, recorded with `script`), in `gate-copy/`, a copy of the folder after step 06 with 9 drafts pending. Node 24.22.2.

- He typed the command with Claude Code's placeholder unchanged, so the approver is recorded as **`YOUR NAME`**. That is Claude Code's instruction error, not the project's.
- Each draft was shown with To, Cc, Subject, the body with the quoted email, and its SHA-256.
- His decisions: **approved** p-d01, p-d02, p-d03, p-d04, p-d05; **deferred** p-d07 (until 2026-12-22 01:09 UTC); **skipped** p-d18 (still pending); then **quit** at p-d19. p-d19 and p-d20 stayed pending. He refused none.
- `gate list` afterwards showed exactly those states.

**After the review, typed by Claude Code** (`logs/24-send-and-reconcile-after-gate.txt`):

| Command | Result | As expected? |
|---|---|---|
| `gate send p-d01` (approved) | `written to outbox/p-d01.json` | Yes |
| `gate send p-d07` (deferred) | `REFUSED: no_approval`, exit 4 | Yes |
| `gate send p-d18` (skipped, pending) | `REFUSED: no_approval`, exit 4 | Yes |
| `gate send p-d01` again | `REFUSED: duplicate`, exit 4 | Yes ("never overwrites") |
| `reconcile --mailbox fixtures/dev` | consistent and complete, 20/20; `outboxWithoutApproval` and `sentWithoutOutbox` empty | Yes |
| `ls outbox` | only `p-d01.json` | Yes |

Not tried: a refusal, editing a draft after approval, and the 24-hour expiry.

## 5. Not covered

- `--live` commands (skipped as asked).
- Node 22, Linux, Windows.
- STOP while a run is in progress.
- Whether a person new to the project understands the README's words: Claude Code ran this, so section 3 is what it noticed, not what a person felt.
