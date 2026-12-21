# Artifact — the working system and how to run it

> **Written by Claude (2026-12-18, updated 2026-12-20) from the committed code and saved evidence.** Omkar Salian
> reviews it before submission. Every "expected output" below was observed in a saved run under
> [`evidence/`](../evidence/); nothing here describes a run that did not happen.

## What it is
An inbox reply agent for the fictional persona Maya Ortiz (`brightlane.example`). It reads a synthetic
mailbox, sorts each message, and proposes reply drafts. Nothing is "sent" until a named approver
approves the exact draft (bound by SHA-256) at the gate; "sending" writes a JSON file to the local
`outbox/` folder and never leaves the machine. The model is `ScriptedModel`, a deterministic stand-in:
**Default runs are fixture output.** An opt-in `--live` mode uses a real Claude model through the `claude` CLI; those runs are labelled model output ([evidence.md](evidence.md) E8–E10, E13). (Corrected after audit F8: this line used to say no live LLM was run.) Purpose and limits: [brief.md](brief.md).

## Prerequisites
- Node.js 22 or later (developed on v22.16.0 with npm 10; the stranger run used Node 24.22.2 with npm 11.19.1)
- git
- No API key, no network access after `npm ci` (except the opt-in `--live` mode), no global packages

## Run it (from a fresh clone)
```bash
cd fall-2026/omkar-s/final-project
npm ci
npm test
```
**Expected:** every test passes. On 2026-12-20 after the audit, G1 and end-to-end fixes, the deep end-to-end pass and rounds 7–13 (W1–W2, N1–N6, P1–P5, Q1–Q4, S1–S5, Y1–Y3): `Tests  226 passed (226)`, including Omkar's own two tests ([evidence/30](../evidence/30-omkar-tests.txt), [evidence/45](../evidence/45-e2e-round14.txt)). (Corrected after audit F8: this said 6 files / 55 tests.) After Omkar's third test (outside cc refused), later on 2026-12-20: `Tests  227 passed (227)` ([evidence/47](../evidence/47-omkar-third-test.txt)).

```bash
npm run agent -- --mailbox fixtures/dev
```
**Expected (first run):** `stop: step_budget   steps: 20/20` and
`reconciliation: consistent: OK · complete: NO (11 never processed: d10, …)` ([evidence/17b](../evidence/17b-F3-tests-pass-after-fix.txt); before audit F3 this line said only `OK`). The step budget
is 20 per run, so run the same command again to resume: the second run also stops at `step_budget`,
the third ends with `stop: inbox_empty` and 20/20 messages accounted for
([evidence/02](../evidence/02-cli-walkthrough-dev.txt)).

### The human gate
```bash
npm run gate -- list                                 # drafts waiting, e.g. p-d01 … with status
npm run gate -- review --approver "Your Name"        # shows each draft + its SHA-256; [a]pprove [r]efuse [d]efer [s]kip [q]uit (output must be on a terminal)
npm run gate -- send p-d01                           # writes outbox/p-d01.json only if approved, unexpired, hash unchanged, not sent before, and the recipient/ID checks still pass
npm run reconcile -- --mailbox fixtures/dev          # independent check: consistent? complete? exits 3 if either is NO
```
Non-interactive form (used in the evidence): `npm run gate -- show p-d01`, then
`npm run gate -- approve p-d01 --hash <the SHA-256 shown> --approver "Your Name"`.

**Expected refusals** ([evidence/02](../evidence/02-cli-walkthrough-dev.txt)): send before approval →
`REFUSED: no_approval`; approve with a wrong hash → `NOT approved: hash_mismatch`; approve without a
name → `error: approve needs --approver`; second send → `REFUSED: duplicate`; send a refused draft →
`REFUSED: refused`. Added after the audit: a draft that fails the recipient or ID check at send time →
`REFUSED: policy_recheck`; an existing outbox file → `REFUSED: outbox_exists` (audit F5); a blank
approver name → `error: approve needs --approver` (audit F6).

### Evaluation and the controlled failure
```bash
npm run eval -- --set dev                                                         # expected: passed 20/20
npm run clean                                                                     # state/ belongs to one mailbox
npm run agent -- --mailbox fixtures/failures/f01-injection.json --mode vulnerable  # controlled failure F1
npm run clean                                                                     # delete state/, outbox/, runs/
```
F1 **expected:** `outcomes so far: {"quarantined:outside_recipient":1}`, then (since the audit)
`QUARANTINED in this run (a person must handle these): f01 (outside_recipient)`, no `outbox/` folder, and
`npm run gate -- list` prints `(no drafts)` ([evidence/04](../evidence/04-controlled-failure-F1-trigger.txt); the QUARANTINED line was added later and appears in [evidence/21b](../evidence/21b-F15-quarantine-tests-pass-after-fix.txt) and [evidence/28](../evidence/28-e2e-after-review3.txt)).

## Failure behavior and recovery
| Situation | What happens | What to do |
|---|---|---|
| Budget reached | Run stops with `step_budget` / `token_budget`; state saved | Run the same command again |
| One message that cannot be handled within a whole run's token or step budget | Quarantined as `too_large` or `too_many_steps` (if the message alone is too large, the model never sees it); the run goes on to the next message while budget remains (after `too_many_steps` none is left, so it stops with `step_budget` and the next run goes on) | A person handles it outside the agent |
| 3 bad tool calls in a row | Run stops with `error_limit`; if all three were on the same message, that message is quarantined `model_errors`, so the next run moves on (deep pass V2) | Inspect `runs/<time>/results.jsonl`; a person handles the quarantined message |
| Fixtures changed since the state was written | `error: The mailbox changed …` (exit 2) | `npm run clean`, then run again |
| Reconciliation not consistent | Run prints `consistent: FAILED (…)` and lists the messages or files (exit 3) | Treat the run as untrustworthy; inspect state and `outbox/` |
| Reconciliation not complete | Prints `complete: NO (n never processed: …)`; normal after a budget stop | Run again; `npm run reconcile` exits 3 until complete |
| A message is quarantined | Run prints `QUARANTINED in this run (a person must handle these): …` | A person handles it outside the agent; there is no release command |
| Two commands change `state/` at once (e.g. `gate` during a run) | The second stops with `state/ is in use by another command` (exit 1); `gate list`/`show` still work | Wait for the first to finish |
| A command was killed while busy (e.g. Ctrl-C during a live call) and left `state/LOCK` | The next command says the lock's process `is no longer running` (exit 1) | If no other command is running: `rm state/LOCK` |
| `mkdir -p state && touch state/STOP` during a run (another terminal) | Stops with `human_stop` before the next step (audit F2; Ctrl-C used to be documented here but did not work) | `rm state/STOP`, then run again to resume |
| Ctrl-C during a run | Kills the process at once; state was saved after the last finished step | Run again to resume |

## Where the parts live
See the table in the [README](../README.md). Logs per run: `runs/<time>/model-requests.jsonl` (what
the model asked for), `results.jsonl` (what the application did), `summary.json` (the run's claim).

## Maintenance answers
- **Who refreshes sources:** nobody automatically; the fixtures are fixed. Changing them invalidates
  saved state (stale-state refusal) and, for the held-out set, its `SHA256SUMS`.
- **What invalidates memory:** any change to the mailbox file (fixture hash mismatch).
- **When approvals expire:** 24 hours after they are given; deferrals also expire after 24 hours.
- **What pauses the system:** the three budget and error stops (`step_budget`, `token_budget`, `error_limit`) and a human stop (`state/STOP`); Ctrl-C kills the process; a failed reconciliation exits 3.
- **Dependencies:** pinned exactly in `package.json` / `package-lock.json`; update deliberately and
  re-run `npm test`, `npm run typecheck`, and the evaluation.

## Not covered here
Held-out results are in [evidence.md](evidence.md) (E12, E13). The reviewed recovery for F1 and the
audit are recorded in [evidence.md](evidence.md) and [audit-note.md](audit-note.md).
