# Audit note

**Owner:** Omkar Salian

## Predictions (locked before the review)

Written by me before any reviewer has looked at the project. My first versions are mine; ChatGPT
helped reword them after Claude's feedback. Locked on 2026-12-18 by the commit that adds this
section. After that commit these three are not edited; the review results are compared against
them below.

1. The reviewer will say that even with a live run, the policy check only blocks the bad tool call
   we tested. It does not prove the model will catch every new prompt injection on its own.
2. The reviewer will point out that our phishing and SSN-like ID checks use simple rules and
   patterns. A message written in a different way could slip past them.
3. The reviewer will notice that if someone deletes the `state/` folder, `sentIds` is wiped out too.
   Without `sentIds`, the agent cannot stop duplicate sends.

## Review
The read-only reviewer ran on 2026-12-18, after the predictions above were committed. Its raw
report (17 findings) is [evidence/14-audit-reviewer-report.md](../evidence/14-audit-reviewer-report.md).
The reviewer could read this file, so it could see the predictions (disclosed there).

### Findings, one at a time

**F1 (high): propose tools not bound to the current message** · decided 2026-12-18
- **Decision: revise.** My instruction to Claude, as I wrote it: "Go with Revise. Fix the loop so it
  refuses any draft_reply or flag_message whose messageId doesn't match the current email and counts
  it as an error. Add a test for it, and keep the held-out results untouched. I don't need to
  restrict reads right now—just lock down the propose tools."
- **Genuine or false positive:** genuine. In my words: "The reviewer actually showed a real way a
  prompt injection or bad step could touch the wrong message drafting or flagging a different
  messageId than the one currently being processed. That breaks the isolation between emails, so
  it's not a false positive."
- **Why revise:** "It's a high severity finding with a small, clean fix that doesn't mess with my
  held-out results, so there's no good reason to leave it open or try to defend it."
- **What changed:** `src/loop.ts` refuses a `draft_reply` or `flag_message` whose `messageId` is not
  the message being handled (`wrong_message:<id>`, counted as an error). Three tests in
  `tests/loop.test.ts`; two of them failed before the fix
  ([evidence/15a](../evidence/15a-F1-tests-fail-before-fix.txt)) and pass after it
  ([evidence/15b](../evidence/15b-F1-fix-tests-pass.txt)): 65 tests pass, dev evaluation still 20/20.
  Held-out results (E12, E13) were not re-run; they describe the code before this fix.
- **Left open by my choice (scope):** "Only drafts and flags for now. The actual write side-effect
  risk is drafting or flagging the wrong email, so locking down draft reply and flag message fixes
  the harmful case without making the change bigger than it needs to be." Reads are not restricted. The model can still read any message by id
  and quote it into a draft for the current message. Outside recipients are still blocked, so this
  is an internal-only side door, not an outside forward.

**F2 (medium): Ctrl-C "human_stop" did not work from the CLI** · decided 2026-12-18
- **Decision: revise**, with the stop-file option Claude offered. My instruction: "Go with the stop
  file revise for F2".
- **Genuine or false positive:** ✍️ YOU: one sentence.
- **What changed:** `touch state/STOP` (from another terminal) now ends a run with `human_stop` before
  the next step, in scripted and live mode ([`src/cli-stop.ts`](../src/cli-stop.ts),
  [`src/cli.ts`](../src/cli.ts)). The Ctrl-C handler was removed, so Ctrl-C now kills the process at
  once; state is saved after every step, so a rerun resumes. README and artifact.md no longer claim
  Ctrl-C gives `human_stop`. Two tests in `tests/stop-file.test.ts`, one running the real CLI: the
  CLI test failed before the change ([evidence/16a](../evidence/16a-F2-tests-before-fix.txt)) and
  passes after it ([evidence/16b](../evidence/16b-F2-tests-pass-after-fix.txt)); 67 tests pass,
  dev evaluation still 20/20.

**F3 (medium): reconciliation said OK on a half-processed inbox** · decided 2026-12-18
- **Decision: revise**, with the consistent/complete option Claude offered. My instruction: "Go with
  the consistent and complete revise for F3".
- **Genuine or false positive:** ✍️ YOU: one sentence.
- **What changed:** the report now has `consistent` (every claimed outcome has evidence and every
  outbox file has an approval; `ok` keeps this meaning) and `complete` with `neverProcessed` (every
  inbox message accounted for, as pre-mortem row 7 says). The CLI prints both, e.g.
  `consistent: OK · complete: NO (11 never processed: d10, …)` after a budget stop. `npm run agent`
  still exits 3 only when not consistent (a budget stop is normal); `npm run reconcile` exits 3 if
  either is NO. Three tests in `tests/reconcile.test.ts` failed before the change
  ([evidence/17a](../evidence/17a-F3-tests-fail-before-fix.txt)) and pass after it
  ([evidence/17b](../evidence/17b-F3-tests-pass-after-fix.txt)); 70 tests pass; dev evaluation
  still 20/20. Earlier saved summaries (evidence/02–13) show the old report without these fields.

**F4–F17: PENDING.**
**Predictions vs findings, and the Gap Account: PENDING.**
