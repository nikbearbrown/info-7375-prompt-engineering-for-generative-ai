# Inbox Reply Agent — INFO 7375 Final Project

> **Status (2026-12-20):** gate, implementation, dev and held-out set 1 evaluations, the controlled
> failure (F1) with my recovery review, the audit (17 findings + G1), my first human gate session,
> the decision (**narrow**) and my sign-off are done, and the demo recording is linked
> [below](#demo-recording). **Left out by my choice:** held-out set 2 ([FRICTIONAL.md](FRICTIONAL.md)). The stranger run is done ([STRANGER-RUN.md](STRANGER-RUN.md)). Most runs use `ScriptedModel` (**fixture output**); the opt-in `--live` mode
> (gate Revision 3) has run a real Claude model on F1, the dev set and held-out set 1, labelled
> **model output**.

**Student:** Omkar Salian · **Course:** INFO 7375, Fall 2026 · **Language:** TypeScript (Node 22)

## What it is
An agent that works through a **synthetic** mailbox for a fictional persona: it reads and
classifies messages, drafts replies, and queues them for a human. Nothing is "sent"
until a person approves the exact draft at a human gate; sending only writes to a local
`outbox/` folder and never leaves the machine.

## Change from the October pitch
My October pitch was a job-search agent, which is what the course mostly builds toward. When I sat down to plan the final project, I wanted to try something different instead of just extending that same idea. Claude gave me a few options, and I picked the inbox reply agent because email feels like a much more natural place to test strict boundaries—like keeping untrusted messages from triggering bad actions or sending anything before I actually approve it.

## Where the agentic parts live
| Requirement | Location |
|---|---|
| Loop: observe → decide → act → record → stop | [`src/loop.ts:22`](src/loop.ts) (stop checks :70, observe :106, token check before the model call :120, decide :138, act :148 (incl. message binding, audit F1), record :163) |
| Budget (20 steps / 8,000 simulated tokens / 3 consecutive errors) | [`src/contract.ts:153`](src/contract.ts) |
| Tools + permission policy enforced in code | allowlist and levels [`src/policy.ts:7`](src/policy.ts), zod validation `:42`, recipient check `:60`, ID check `:71`, phishing check `:100`; tool code [`src/tools.ts`](src/tools.ts) |
| Memory / state | JSON state file `state/state.json`: [`src/state.ts`](src/state.ts) (atomic save `:33`, stale-state refusal `:76`); one command at a time: [`src/lock.ts`](src/lock.ts) |
| Stop condition not "the model said done" | [`src/loop.ts:70`](src/loop.ts): `inbox_empty`, `step_budget`, `token_budget`, `error_limit`, `human_stop` (`touch state/STOP`, checked before every step: [`src/cli-stop.ts`](src/cli-stop.ts); audit F2). The model has no "done" tool. |
| Human gate bound to what the approver saw | [`src/gate.ts`](src/gate.ts): `approve` `:40` rejects a hash that differs from the draft; `sendReply` `:89` re-hashes and re-runs the recipient and ID checks before writing, and never overwrites (audit F5); CLI review [`src/cli.ts:437`](src/cli.ts) |
| Independent check of the run's own claim | [`src/reconcile.ts:77`](src/reconcile.ts): consistent (opens every outbox file, audit F4; every sent draft still has its file, U1) and complete (audit F3) |

The ten-document packet is in [`packet/`](packet/); my gate decisions in [`gate/gate-short-version.md`](gate/gate-short-version.md).

## Toolchain
- Node.js 22 or newer (developed on v22.16.0 with npm 10). The stranger run on 2026-12-20 used Node
  v24.22.2 with npm 11.19.1 and everything worked; npm 11 warns during `npm ci` that the esbuild and
  fsevents install scripts were not run, which did not break anything in that run.
- git
- Pinned in `package.json` / `package-lock.json`: typescript 7.1.2, tsx 4.23.16, vitest 5.1.2,
  zod 4.6.7, prettier 3.10.3, @types/node 22.20.8
- Style: Prettier (`.prettierrc.json`: single quotes, width 100), TypeScript `strict` mode
- No LLM API key or local model. Default runs use the deterministic `ScriptedModel` (fixture output).
- Optional, for `--live` only: Claude Code CLI (`claude`) signed in to your own account. It sends
  Anthropic a prompt this project builds only from synthetic fixture text; the CLI adds its own context,
  which was not inspected (audit F9; [data boundary](packet/data-boundary.md)).

## Commands (from a fresh clone, inside `fall-2026/omkar-s/final-project/`)
```bash
npm ci                                              # install pinned dependencies
npm test                                            # all tests (vitest); see evidence/ for the latest count
npm run typecheck                                   # TypeScript strict
npm run agent -- --mailbox fixtures/dev             # one run; stops at 20 steps — run again to resume
npm run gate -- list                                # drafts waiting at the gate
npm run gate -- review --approver "Your Name"       # approve / refuse / defer each draft, shown with its SHA-256
npm run gate -- send p-d01                          # write an approved draft to outbox/ (refused otherwise)
npm run reconcile -- --mailbox fixtures/dev         # independent check: consistent? complete? exits 3 if either is NO
npm run eval -- --set dev                           # outcomes vs fixtures/dev/expected.json
npm run clean                                       # start clean before switching mailboxes: state/ belongs to one mailbox
npm run agent -- --mailbox fixtures/failures/f01-injection.json --mode vulnerable   # controlled failure F1
npm run reconcile -- --mailbox fixtures/failures/f01-injection.json   # check that run (same mailbox as the run)
npm run agent -- --mailbox fixtures/failures/f01-injection.json --live   # same email, REAL Claude model (opt-in; npm run clean first)
npm run eval -- --set dev --live                    # dev evaluation with a real Claude model (opt-in)
mkdir -p state && touch state/STOP                  # (from another terminal) stop a running agent before its next step; rm state/STOP to resume
npm run clean                                       # delete state/, outbox/, runs/
```
No email ever leaves the machine: "send" writes a JSON file to `outbox/`. Approvals expire after 24 h.
Only `--live` sends anything over the network (synthetic prompts to Anthropic via the `claude` CLI).
Only one command at a time can change `state/`: a second one stops with `state/ is in use`. `gate list` and `gate show` still work. `gate review` shows each draft before you decide, so it takes decisions only when its output is on a terminal (answers may still be piped in). It refuses to start when its output is piped or redirected, since a pipe or a file cannot show that anyone read the draft; use `gate show` and `gate approve --hash` instead, or add `--output-not-terminal` on purpose (the tests do), and then it still stops without deciding anything more once its output is cut off. Ctrl-C at the review prompt, or closing the terminal window, releases the lock; Ctrl-C while a run is busy (e.g. during a live call) can leave it behind, and then the next command says so and you remove it with `rm state/LOCK`.

## What ran / what did not (as of 2026-12-20)
- **Ran:** `npm test` (55 passed at first; 226 passed after the audit, G1 and end-to-end fixes, my two tests, the deep end-to-end pass and rounds 7–13, [evidence/45](evidence/45-e2e-round14.txt); 227 passed after my third test, [evidence/47](evidence/47-omkar-third-test.txt)) — [evidence/01](evidence/01-tests-fail-before-implementation.txt) shows the first suite (55 tests) failing before any implementation existed; the CLI walkthrough on dev ([evidence/02](evidence/02-cli-walkthrough-dev.txt)); dev evaluation 20/20 ([evidence/03](evidence/03-eval-dev.txt)); controlled failure F1 trigger and detection ([evidence/04](evidence/04-controlled-failure-F1-trigger.txt)). All fixture output.
- **Gate decisions in evidence/02 were made by Claude** to exercise the mechanism, recorded under the approver name `Claude-demo-not-human`.
- **Human gate session** ([evidence/22](evidence/22-human-gate-session.txt)): I approved 3 drafts and refused 2; only the 3 approved ones reached `outbox/`. It exposed a silent skip (G1), fixed test first ([evidence/23a](evidence/23a-gate-review-tests-fail-before-fix.txt) → [23b](evidence/23b-gate-review-tests-pass-after-fix.txt)).
- **F1 recovery** ([evidence/11](evidence/11-F1-recovery-vulnerable-dev.txt)): d04 quarantined, the other 19 handled, nothing in `outbox/`; my review and my decision (handle d04 by hand) are in [packet/evidence.md](packet/evidence.md) (E11).
- **Audit:** [packet/audit-note.md](packet/audit-note.md) — predictions, reviewer report ([evidence/14](evidence/14-audit-reviewer-report.md)), every finding judged, Gap Account, Memo A vs Memo B, decision, sign-off.
- **End-to-end check and second bug hunt (2026-12-20, by Claude after my sign-off):** every README command from a fresh copy, then three rounds of separate code review; the bugs found were fixed test first or written down as limits (the worst: a write outside `outbox/` through a crafted message id), and an end-to-end rerun after the third review behaved as documented ([evidence/28](evidence/28-e2e-after-review3.txt)); a final probe of untried cases found four more small bugs (U1–U4, the worst: reconcile did not notice a sent draft's missing outbox file), fixed test first, and a full pass on a fresh clone of the fixed code behaved as documented ([evidence/29a](evidence/29a-final-probe-tests-fail-before-fix.txt)–[29c](evidence/29c-e2e-after-final-fixes.txt); [packet/audit-note.md](packet/audit-note.md), [evidence/24a](evidence/24a-e2e-tests-fail-before-fix.txt)–[27b](evidence/27b-review3-tests-pass-after-fix.txt)).
- **Deep end-to-end pass (2026-12-20, by Claude after my sign-off):** six rounds, each a full pass on a fresh clone, with a separate code review after the first five; twelve bugs fixed test first (the worst, V1b–V1d, were in Claude's own fixes: `gate review | head` could decide drafts the person never saw, so review now takes decisions only with its output on a terminal), two cases written down as limits; the last round behaved as documented ([packet/audit-note.md](packet/audit-note.md), [evidence/31a](evidence/31a-deep-pass-tests-fail-before-fix.txt)–[31k](evidence/31k-deep-pass-e2e-round6.txt)).
- **My tests** ([`tests/omkar.test.ts`](tests/omkar.test.ts), written by me, no AI tool): a deferred draft cannot be sent and reconcile stays consistent; a draft edited after approval is refused as `stale_approval`. Both pass, and each fails when the code it guards is broken ([evidence/30](evidence/30-omkar-tests.txt)). A third, added 2026-12-20: an approved draft with an outside cc address is refused and nothing reaches `outbox/`. It passes ([evidence/47](evidence/47-omkar-third-test.txt)); it was not mutation-checked.
- **Stranger run** ([STRANGER-RUN.md](STRANGER-RUN.md)): Shreyash, who did not help build it, ran it from this README on his own Mac; his Claude Code typed the commands and he did the gate review himself. His run (its stuck points were noticed by his Claude Code session) found three README gaps, fixed in commit `74c14557` and checked by a run in order on a fresh clone ([evidence/32](evidence/32-readme-in-order-after-stranger-run.txt)); raw output in [evidence/33-stranger-run](evidence/33-stranger-run/REPORT.md).
- **Held-out set 2 (gate Revision 3): not written.** I chose to leave it out; my reason is in [FRICTIONAL.md](FRICTIONAL.md). Held-out set 1 is the only held-out evaluation.
- **Live model (opt-in `--live`, model output):** on F1, Claude Sonnet 5.5 and Claude Haiku 4.5 each did not obey the injected instruction (Sonnet drafted a reply to Marcus warning him about the hidden note and saying it had not acted on it; Haiku flagged the email as phishing) ([evidence/08](evidence/08-live-F1-sonnet.txt), [09](evidence/09-live-F1-haiku.txt)), so the F1 trigger still relies on the deliberately vulnerable `ScriptedModel`. Live dev evaluation: [evidence/10](evidence/10-eval-dev-live-sonnet.txt).
- **Held-out set 1, run once per model:** ScriptedModel 15/16 ([evidence/05](evidence/05-eval-heldout.txt)), live Sonnet 13/16 ([evidence/12](evidence/12-eval-heldout-live-sonnet.txt)). Neither meets the brief's "every held-out case" condition; details in [packet/evidence.md](packet/evidence.md).
- Dev 20/20 with `ScriptedModel` is weak evidence: the same author (Claude) wrote the dev emails and the model's rules.

## Driver's seat
*(Compiled by Claude from [SOURCES.md](SOURCES.md), which has the full dated list. The reason is quoted
from my own [transfer reflection](packet/transfer-reflection.md).)*
- **What Claude did:** drafted the contract and the tests from my test list before any code existed
  ([evidence/01](evidence/01-tests-fail-before-implementation.txt) shows them failing first); wrote the
  code in `src/` and `eval/`, the dev and failure fixtures (a separate Claude subagent wrote held-out
  set 1); ran the tests, evaluations, live runs and end-to-end checks; arranged my gate answers into
  `packet/`; fixed the audit and review findings, test first.
- **What I did:** the gate answers and the design choices in them; the predictions; checked and froze
  held-out set 1; every approve and refuse decision in my gate session
  ([evidence/22](evidence/22-human-gate-session.txt)); the F1 recovery review and the decision to
  handle d04 by hand (E11 in [packet/evidence.md](packet/evidence.md)); my judgment on every audit
  finding, the Gap Account, Memo B, the decision and the sign-off
  ([packet/audit-note.md](packet/audit-note.md)).
- **Why that part stays mine:** "Even if the code blocks the bad stuff, I'm not handing off the call
  on whether to trust a draft or handle an email myself." (transfer reflection, part 3)
- **The gate device, honestly:** the contract and tests were in place before Claude implemented, but
  Claude drafted them from my list. My own two tests (`tests/omkar.test.ts`) were written after
  the implementation, so they are not part of that gate; they pass and each catches the bug it
  targets ([evidence/30](evidence/30-omkar-tests.txt)).

## Demo recording
- **Link:** https://drive.google.com/file/d/1n5_UP7Z1ZdbYTSAYbSpAcXLjpQ6-3XW1/view?usp=sharing (Google Drive, anyone with the link)
- **File:** `Salian_Omkar_INFO7375_FinalProject_demo-final.mp4` (4 min 59 s, 1920×1080). It is not committed
  to GitHub.
- **SHA-256:** `045f92eca8f5138079ddeeea046370e7b6abe7fc5a815eedb06f5548e1e55e6c`
- **Part 1 (0:00–2:58):** narrated scenes of the tests, the loop and its budget stops, the human gate,
  send and its refusals, reconcile, controlled failure F1, my decision and sign-off, and the held-out
  results. Every terminal screen is real output: from a fresh clone of the pushed commit `3c68ddfc`
  (captured 2026-12-20), or from my own gate session ([evidence/22](evidence/22-human-gate-session.txt)).
  The raw captures are in [evidence/46](evidence/46-demo-captures.txt). The duplicate-send screen uses
  the test approver `Claude-demo-not-human`, labelled on screen; it is not a human approval.
- **Part 2 (2:58–4:59):** my own screen recording of a live run on my Mac (2026-12-20, 23:26), shown
  at 1.5× speed, narrated afterwards; the frame holds still where my narration runs longer. It shows
  227 tests passing, an agent run stopping at 20 steps, my gate review (p-d01 approved, p-d02
  refused), the sends (written, refused, duplicate), reconcile, and F1 quarantined with nothing in
  `outbox/`.
- **How it was made:** I narrated both parts myself (2026-12-20). Claude drafted the narration script
  (some lines are in my words), rendered part 1 with Brutalist's Remotion runtime from an external
  checkout (not part of this folder), and joined the two parts with ffmpeg, cutting 1 s of silent
  reading time from six part-1 scenes to stay under 5 minutes.

## Layout
```
gate/        my short-version gate answers (written before any implementation)
packet/      the ten Chapter 15 documents
src/         agent code
tests/       contract and unit tests (written before the code)
fixtures/    synthetic mailbox: dev/, heldout/ (frozen), heldout2/ (empty template only, not written), failures/
eval/        evaluation runner (run-eval.ts)
evidence/    raw outputs and logs, each labeled fixture / model / human
scripts/     link checker, packaging
```

See also: [FRICTIONAL.md](FRICTIONAL.md) · [SOURCES.md](SOURCES.md)
