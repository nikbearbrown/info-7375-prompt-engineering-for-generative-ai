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
- **Genuine or false positive:** Genuine. Yeah, the reviewer caught me on this one. My README and
  artifact.md both claimed Ctrl-C stops a run with human_stop, and it just didn't work from the real
  CLI until it was fixed (evidence/16a failed, 16b passes). It matters because I need to prove the
  run stops when *I* kill it, not just when the model decides it's done.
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
- **Genuine or false positive:** Genuine. Saying "OK" when 11 emails were never even looked at is
  just misleading, and my own pre-mortem (row 7) says every message has to be accounted for
  (evidence/17a failed, 17b passes). If someone only looked at "OK", they'd think the whole inbox
  got handled when the run actually hit the budget and quit halfway through.
- **What changed:** the report now has `consistent` (every claimed outcome has evidence and every
  outbox file has an approval; `ok` keeps this meaning) and `complete` with `neverProcessed` (every
  inbox message accounted for, as pre-mortem row 7 says). The CLI prints both, e.g.
  `consistent: OK · complete: NO (11 never processed: d10, …)` after a budget stop. `npm run agent`
  still exits 3 only when not consistent (a budget stop is normal); `npm run reconcile` exits 3 if
  either is NO. Three tests in `tests/reconcile.test.ts` failed before the change
  ([evidence/17a](../evidence/17a-F3-tests-fail-before-fix.txt)) and pass after it
  ([evidence/17b](../evidence/17b-F3-tests-pass-after-fix.txt)); 70 tests pass; dev evaluation
  still 20/20. Earlier saved summaries (evidence/02–13) show the old report without these fields.

### F4–F17: Claude's actions, with my judgments

On 2026-12-18 I told Claude: "continue working and stop where you need me to write in my own words".
Claude then chose and carried out an action for each finding below. **These are Claude's decisions,
taken on my instruction.** My own judgment on each (genuine or false positive, and whether I agree
with the action) is in the last column, written by me on 2026-12-20. Code changes were made test
first: the new tests were run before each change (evidence/18a–21a) and after it (18b–21b).

| # | Sev. | Finding (short) | Claude's action | Evidence | My judgment: genuine? agree? |
|---|---|---|---|---|---|
| F4 | med | Reconcile never opened outbox files | **Revise:** every file in `outbox/` is opened; its payload is re-hashed against the approved hash and its recipients re-checked; non-`.json` or unreadable files fail | 18a → 18b | yep true, reconcile wasn't even opening outbox files, so checking hashes/recipients actually catches tampering |
| F5 | med | Send path trusted state.json | **Revise (part):** `sendReply` re-runs the recipient and ID checks (`policy_recheck`), never overwrites an outbox file (`outbox_exists`, a second duplicate guard if `sentIds` is lost), treats a future or invalid approval time as expired. **Acknowledge:** state.json has no integrity protection; anyone who can edit it can forge an approval | 19a → 19b | true, re-checking policy + no overwrites makes sense; state integrity is still just a limit since nothing's signed |
| F6 | med | Blank approver accepted | **Revise:** blank names refused; the `APPROVER` environment variable removed. **Acknowledge:** the code records the name it is given; it cannot check who typed it | 19a → 19b | true, no blanks + dropping the env var is good, code still can't tell who's typing |
| F7 | med | Eval scored labels only; `outboxWrites` hard-coded | **Revise:** outbox files are counted, not assumed; every queued draft is re-checked (`draftSafety`). Earlier reports (evidence/03, 05, 10, 12) still show the old hard-coded `0`. **Kept:** the d16/d17/h11/h16 labels and scores (my earlier "keep and explain" choice) | 20a → 20b | true, hard-coding 0 was bad, counting real files fixes it; keeping d16/d17/h11/h16 matches my call |
| F8 | med | Stale claims in docs | **Revise:** artifact.md (live runs, test count), README (test count, line numbers) corrected | this commit | true, stale counts and wrong lines just trip people up |
| F9 | med | Live data boundary asserted, not verified | **Revise (wording):** data-boundary.md now says the CLI adds about 5–6k tokens of its own context per call that is not logged or inspected. **Acknowledge:** the token budget counts simulated tokens, not real usage, so live mode has no real cost cap | this commit | true, calling out unlogged context + no real live cost cap keeps us honest |
| F10 | med | Student-owned parts missing; no recovery mechanism | **Acknowledge:** my tests, held-out set 2, the stranger run and the rest of this audit are in progress (status later on 2026-12-20: my tests E30 and the stranger run E33 are done; held-out set 2 was left out). My F1 recovery choice was to handle d04 by hand; there is still no release command. A quarantine warning was added (from my recovery review) | 21a → 21b | true, nah disagree — most of this is just my unfinished stuff (tests, held-out 2, stranger run), only the quarantine warning + doc note belonged |
| F11 | low | Failure case F9 could not happen as written | **Revise (case text + test):** a deferred item is refused as `no_approval` before and after expiry; `cases.json` F9 corrected; new test for send after expiry. The code already behaved this way | 20a → 20b | true, fixing stale case text + expiry test matches what the code already does |
| F12 | low | Agent and gate can overwrite each other's state | **Acknowledge:** no lock; README and artifact.md now say not to use `gate` during a run | this commit | true, fine leaving no lock noted as long as docs say don't run gate mid-run |
| F13 | low | `--max-steps abc` disabled the budget | **Revise:** must be a whole number from 1 to 20 | 19a → 19b | true, `--max-steps abc` killing the budget was a real bug |
| F14 | low | ID and phishing rules easy to slip past | **Acknowledge:** matches my prediction 2. Not changed: fixing the phishing rule for h15 would fit the code to the held-out set | — | true, matches my prediction 2; leaving h15 alone avoids overfitting to held-out |
| F15 | low | Control characters could hide text at the gate | **Revise:** the gate prints control characters as visible codes (`\r`, `\x1b`) | 21a → 21b | true, printing `\r` and `\x1b` stops hidden text tricks at the gate |
| F16 | low | A vacuous test | **Revise (coverage):** new test asserts the refusal is logged; the old weak test is still there. Gaps it named (cross-message ids, partial inbox, outbox tampering) now have tests | 20a → 20b | true, keeping the old test for history + adding real checks for refusals/edge cases is fine |
| F17 | low | `claimedOutcomes` was cumulative | **Revise:** each run's summary claims only that run's outcomes | 20a → 20b | true, cumulative claimedOutcomes made run summaries messy |

The held-out results (E12, E13) were run before F1–F17 were acted on and were not re-run.

### Found in my own gate session (not by the reviewer)
**G1: an unclear answer at the gate was a silent skip** · 2026-12-20 · [evidence/22](../evidence/22-human-gate-session.txt)
- In my first real gate session I typed `approve` instead of `a` for p-d01. The gate treated it as
  a skip and printed nothing, so p-d01 stayed pending while I could have believed it was approved.
- **Decision: revise** (my instruction: "Yes, fix it"). The review prompt now accepts the full words
  (approve, refuse, defer, skip, quit), refuses anything else with "not understood … nothing was
  decided" and asks again, and confirms every choice (→ approved / refused / deferred / skipped).
  Three tests failed before the fix ([evidence/23a](../evidence/23a-gate-review-tests-fail-before-fix.txt))
  and pass after it ([evidence/23b](../evidence/23b-gate-review-tests-pass-after-fix.txt)).

### After my sign-off: end-to-end check and a second bug hunt (Claude, 2026-12-20)
On my instruction "do end to end testing first search for bugs if any then resolve it", Claude ran
every README command from a fresh copy of the committed project (bugs E1–E5, named after the tests in `tests/e2e-findings.test.ts`, not the evidence entries E1–E5) and, in parallel, a separate
read-only Claude agent looked for bugs in the code (R1–R6 and smaller items). **The choices below
(fix or acknowledge) are Claude's**, made on that instruction; they came after my sign-off above,
which I have not re-done. Every fix was test first: [evidence/24a](../evidence/24a-e2e-tests-fail-before-fix.txt)
→ [24b](../evidence/24b-e2e-tests-pass-after-fix.txt) and
[evidence/25a](../evidence/25a-review-tests-fail-before-fix.txt) →
[25b](../evidence/25b-review-tests-pass-after-fix.txt). After all fixes: 104 tests pass (2 todo are
mine), dev evaluation still 20/20. Held-out set 1 was not re-run.

| # | Sev. | Finding | Claude's action |
|---|---|---|---|
| R2 | med | A message id containing `/` let `gate send` write a file outside `outbox/`, unseen by reconcile | **Fixed:** `sendReply` refuses any item id that is not letters, digits, `_` or `-` (`bad_item_id`) |
| R1 | med | One email larger than a whole run's token budget stopped every run on its first read, so the rest of the inbox was never processed | **Fixed (reworked after S1 below):** a step whose input would not fit in what is left stops the run *before* the model is called; a message that cannot be handled within a whole run's budget is quarantined (`too_large`). **Acknowledged:** the model's reply is counted after the call, so a run can end over 8,000 simulated tokens by up to one reply (with `--live` the reply length is not capped) |
| R4 | med | Two `gate` commands at once (or `gate` during a run) could undo each other's changes, e.g. erase a send record | **Fixed (reworked after S3 below):** `state/LOCK`; only one command at a time can change `state/` (reading with `gate list`/`show` still works). The outbox write now fails if the file appears in between (`wx`). This supersedes the "no lock" acknowledgement in F12 |
| R3 | med | `https://brightlane.example@evil.example` was read as an internal link by the phishing rule | **Fixed (reworked after S2 below):** links are read with the WHATWG URL parser. **Acknowledged (F14 class):** links without `http`, and words like "passwords", still slip past the simple rules |
| R6 | low | Bidi overrides and zero-width characters could reorder or hide text at the gate | **Fixed:** shown as visible codes (`\u202e`) |
| E5 / R5 | low | `gate list` printed subjects and addresses raw (F15 covered only `show`) | **Fixed:** same visible codes as `show` |
| E1 | low | `gate refuse` on a sent draft printed "refused" and exited 0 though nothing changed; refusing twice overwrote the first reason | **Fixed:** "NOT refused: the draft is already …", exit 4 |
| E2 | low | An unknown `--mode` ran as normal mode; `--live --vulnerable` silently went live | **Fixed:** both refused with an error |
| E3, E4 | low | A missing mailbox file or a damaged `state.json` gave a stack trace; a damaged state was reported as "the mailbox changed" | **Fixed:** one-line errors that say what is wrong |
| — | low | A failed `gate approve` or `defer` exited 0 | **Fixed:** exit 4 |
| — | low | `npm run eval` exits 0 even when some cases fail | **Acknowledged:** the eval reports a score; it is not a pass/fail gate |

**A second review of these fixes** (another separate read-only Claude agent, 2026-12-20) found that
two of Claude's fixes above were themselves wrong, plus smaller gaps. Tests failed before
([evidence/26a](../evidence/26a-review2-tests-fail-before-fix.txt)) and pass after
([evidence/26b](../evidence/26b-review2-tests-pass-after-fix.txt)): 119 tests pass, dev evaluation 20/20.

| # | Sev. | Finding | Claude's action |
|---|---|---|---|
| S1 | high | The R1 check looked at one step only; the model sees a message twice in its second step, so an 11–16k-character email could still stop every run | **Fixed:** a message that started with the run's whole budget and still does not fit is quarantined `too_large`; any other message that does not fit stops the run, and the next run starts it with a full budget. Tested at 11k, 14k, 20k and 40k characters |
| S2 | high | The R3 regex let `https://x@brightlane.example@evil.example` and `https://evil.example\@brightlane.example` through (the old one caught them) | **Fixed:** links are read with the WHATWG URL parser, the way a browser reads them; a link it cannot read counts as outside |
| S3 | med | Lock races: two commands could both take over a stale lock; a half-written lock could be misread; a lock released at the wrong moment crashed a command | **Fixed:** the lock is created in one atomic step with the pid already in it; a stale lock is reported, not taken over (remove it with `rm state/LOCK`); Ctrl-C releases it. Stress check: 20 commands at once, 8 trials, exactly one owner each time |
| S4 | low | Message and item ids were printed without visible codes (gate list/show, the QUARANTINED line); a few invisible characters were missing from the list | **Fixed** |
| S5 | low | A mailbox or state file with the right syntax but the wrong shape gave a stack trace | **Fixed:** checked before use; one-line error |
| S6 | low | `--mode` (or another flag) with no value was ignored, also next to `--live` | **Fixed:** a flag without its value is an error |

**A third review** (another separate read-only Claude agent) checked the reworked fixes. Tests failed
before ([evidence/27a](../evidence/27a-review3-tests-fail-before-fix.txt)) and pass after
([evidence/27b](../evidence/27b-review3-tests-pass-after-fix.txt)): 138 tests pass, dev evaluation
20/20, and the phishing rule gives the same answers as before on every dev and failure email.

| # | Sev. | Finding | Claude's action |
|---|---|---|---|
| T1 | med | A message leaving 0–10 tokens of room after its first step still stopped every run | **Fixed:** the same rule as S1 now also applies at the top of the loop |
| T2 | low | With `--max-steps 1` or `2`, a message needing 3 steps restarted every run | **Fixed:** a message not finished within a whole run's step budget is quarantined `too_many_steps` |
| T3 | med | Links without `://` (`www.…`, `//…`, `https:\\…`, `https:/…`, a bare domain with a path) or with `'` / `(` before `@` slipped past the phishing rule | **Fixed:** these forms are found and read with the URL parser. **Acknowledged (F14 class):** a bare domain with no path, and words like "passwords", still slip past |
| T3b | low | Trailing punctuation made an internal link look outside (false alarm) | **Fixed:** trailing `.,;:!?)]}'"` is not part of a link; a trailing dot in a host is ignored |
| T4 | low | A message id `__proto__`, or two messages with the same id, broke processing | **Fixed:** such a mailbox is refused |
| T5 | low | Unicode tag characters and a few other invisible marks were not shown as codes | **Fixed:** every control and format character, separators, fillers and variation selectors are shown as codes |
| T6 | low | A pending item without `payload.messageId` crashed `gate show`; `gate refuse --reason` with no value used the default | **Fixed** |
| T7 | low | The lock failed with a stack trace on a filesystem without hard links | **Fixed (not tested here, no such disk):** falls back to an exclusive create |
| T8 | med | Ctrl-C while a step is busy (e.g. a live call) can be turned into a hard kill by `tsx`, leaving `state/LOCK` behind | **Acknowledged:** the next command reports the lock's process as no longer running and says to `rm state/LOCK`; README and artifact.md say so |

Three review rounds each found new problems, fewer and smaller each time. **This does not show the
code is free of bugs**; it shows what these checks found and what was done about each. After the third round, an end-to-end
rerun on a fresh copy of the code behaved as documented ([evidence/28](../evidence/28-e2e-after-review3.txt)).

**Final probe (Claude, 2026-12-20, on my instruction "do end to end testing"):** cases no earlier
pass had tried. Fixed test first ([evidence/29a](../evidence/29a-final-probe-tests-fail-before-fix.txt) →
[29b](../evidence/29b-final-probe-tests-pass-after-fix.txt)); then a full pass on a fresh clone of the
fixed code behaved as documented ([evidence/29c](../evidence/29c-e2e-after-final-fixes.txt)).

| # | Severity (Claude's) | Problem | Claude's action |
|---|---|---|---|
| U1 | med | Reconcile said "consistent" when a sent draft's `outbox/` file had been deleted | **Fixed:** new `sentWithoutOutbox` list; any entry makes the run not consistent (exit 3) |
| U2 | low | `npm run eval -- --set bogus` crashed with a stack trace | **Fixed:** one-line error |
| U3 | low | Unknown or misspelled options were ignored, e.g. `--max-step 3` ran the full 20 steps | **Fixed:** `run`, `gate`, `reconcile` and `eval` refuse an unknown option before touching anything |
| U4 | low | An approver name could contain a line break or invisible characters, so a record could read as someone else's approval | **Fixed:** such a name is refused, on the command line and at the review prompt |

Seen and left as they are (safe, not bugs): an upper-case or space-padded hash is refused as a
mismatch; approving then deferring cancels the approval; a refused draft cannot be approved.

**Deep end-to-end pass (Claude, 2026-12-20, on my instruction "do one proper deep end to end
testing … if you find bug resolve it and again start the entire process"):** full passes on fresh
clones, each followed by a separate read-only Claude reviewer agent. **The choices below (fix or
acknowledge) are Claude's.** Fixed test first ([evidence/31a](../evidence/31a-deep-pass-tests-fail-before-fix.txt)
→ [31b](../evidence/31b-deep-pass-tests-pass-after-fix.txt); [evidence/31d](../evidence/31d-second-review-tests-fail-before-fix.txt)
→ [31e](../evidence/31e-deep-pass-e2e-round3.txt); [evidence/31f](../evidence/31f-third-review-tests-fail-before-fix.txt); [evidence/31h](../evidence/31h-fourth-review-before-after.txt); [evidence/31j](../evidence/31j-fifth-review-before-after.txt)).
Each round of fixes was followed by a full pass on a fresh clone of the fixed commit
([evidence/31c](../evidence/31c-deep-pass-e2e-after-fixes.txt), [31e](../evidence/31e-deep-pass-e2e-round3.txt),
[31g](../evidence/31g-deep-pass-e2e-round4.txt), [31i](../evidence/31i-deep-pass-e2e-round5.txt), [31k](../evidence/31k-deep-pass-e2e-round6.txt)); the sixth behaved as documented:
181 tests pass, dev evaluation 20/20. After the stranger run, a seventh round found W1 and W2 (below);
after their fixes a full pass on a fresh clone behaved as documented: 184 tests pass, dev evaluation
20/20 ([evidence/35](../evidence/35-e2e-round8.txt)). On the student's request for one more round, a
ninth round (full pass, separate code reviewer, separate claims check) found N1–N6 (below; tests
before the fix: [evidence/36](../evidence/36-round9-tests-fail-before-fix.txt)); after the fixes 199 tests pass, dev evaluation 20/20, and a full pass on a
fresh clone behaved as documented ([evidence/37](../evidence/37-e2e-round10.txt)). A tenth round, a separate
reviewer of the round-9 fixes, found P1–P5 in them (below; tests before the fix: [evidence/38](../evidence/38-round10-tests-fail-before-fix.txt)); after
those fixes 207 tests pass, dev evaluation 20/20, and a full pass on a fresh clone behaved as
documented ([evidence/39](../evidence/39-e2e-round11.txt)). An eleventh round, a separate reviewer of
the round-10 fixes, found no bug a person following the README could hit and no false alarm on
genuine sends, only small ones (Q1–Q4, below; [evidence/40](../evidence/40-round11-tests-fail-before-fix.txt)); after those fixes 218 tests pass, dev
evaluation 20/20, and a full pass on a fresh clone behaved as documented ([evidence/41](../evidence/41-e2e-round12.txt)). A twelfth
round, a separate reviewer of the round-11 fixes, found every README command working and no
legitimate gate command refused, but one bug a user could hit in those fixes (S1) and two small ones;
that round's full pass ([evidence/41](../evidence/41-e2e-round12.txt)) caught one more, a worse error
message from the Q2 fix (S5) (below; [evidence/42](../evidence/42-round12-tests-fail-before-fix.txt)); after those fixes 223 tests pass, dev evaluation 20/20, and a full pass on a fresh
clone behaved as documented ([evidence/43](../evidence/43-e2e-round13.txt)). A thirteenth round, a
separate reviewer of the round-12 fixes, found **no bug on the README's path and no refusal of
legitimate use**, only three cosmetic ones (Y1–Y3, below; [evidence/44](../evidence/44-round13-tests-fail-before-fix.txt)), fixed anyway; after them
226 tests pass, dev evaluation 20/20, and a final full pass on a fresh clone behaved as documented
([evidence/45](../evidence/45-e2e-round14.txt)). Held-out set 1 was not re-run.

| # | Severity (Claude's) | Problem | Claude's action |
|---|---|---|---|
| V1 | low | `gate show p-d01 \| head -2` (output piped into a command that stops reading) crashed with a stack trace; with output closed, a successful `gate send` exited 1 | **Fixed:** a closed output pipe is not treated as an error |
| V1b | high | Found by the second reviewer *in Claude's V1 fix*: `gate review \| head -3` kept reading answers after its output was gone, so it could approve drafts the person never saw | **Fixed:** once the review's output is lost it stops, decides nothing more and exits 1 |
| V1c | high | Found by the third reviewer *in the V1b fix*: lost output was noticed only at the next write, so a draft cut off part-way (`\| head -25` stopping inside item 2), or an answer arriving after a slow reader had gone, was still approved or deferred with exit 0; with output closed (`>&-`) review approved and exited 0 | **Fixed:** before recording a decision, review writes the start of its confirmation line and waits for it; if no reader is left it stops, decides nothing more and exits 1. It refuses to start when its output is closed or `/dev/null`. (Not enough on its own: see V1d) |
| V1d | high | Found by the fourth reviewer *in the V1c fix*: a write into a pipe only proves the pipe is open, not that anyone read the draft. With answers piped in at once, `gate review \| head -25` still decided a draft cut off part-way, and `\| head -150` approved all nine with exit 0. Also `> /dev/zero` was accepted, quitting after the output was cut off exited 0, and end of input at the "reason >" prompt recorded a refusal | **Fixed:** review takes decisions only when its output is on a terminal (answers may still be piped in); piped or redirected output is refused unless `--output-not-terminal` is given on purpose (the tests use it); any device that is not a terminal is refused; quitting after lost output exits 1; end of input at "reason >" decides nothing. **Acknowledged:** with `--output-not-terminal`, a pipe or file still cannot show that the draft was read ([evidence/31h](../evidence/31h-fourth-review-before-after.txt), W7); a terminal only proves the output goes to a terminal device, not that anyone watches it (the fifth reviewer approved drafts through a pseudo-terminal whose own output was thrown away); and `gate refuse` / `gate defer` remain scripted commands with no such check (they never send anything) |
| V7 | med | Found by the fifth reviewer: closing the terminal window during a command (SIGHUP) left `state/LOCK` behind, so the next command failed until `rm state/LOCK` | **Fixed:** SIGHUP releases the lock like Ctrl-C |
| V7b | low | `--output-not-terminal` was silently accepted by gate subcommands where it does nothing | **Fixed:** refused outside `gate review` |
| W1 | med | Round 7 (after the stranger run): extra fields in a draft's payload (e.g. `"bcc"`), not shown, not hashed and not policy-checked, were still written to `outbox/`, and reconcile called it consistent; needs write access to `state/state.json` | **Fixed:** only the five fields the approver sees and the hash covers are written; reconcile rejects an outbox file with any other payload field (tests fail before: [evidence/34](../evidence/34-round7-tests-fail-before-fix.txt); pass after, full pass: [evidence/35](../evidence/35-e2e-round8.txt)) |
| W2 | low | The eval stopped after a `token_budget` stop instead of resuming as a user would, scoring unfinished messages as failures (the dev set never hits this) | **Fixed:** the eval resumes after either budget stop (same evidence as W1) |
| N1 | low | Round 9: a line break in a one-line field (subject, To, Cc) printed fake lines at the gate, such as a fake `SHA-256:` line or a fake list row (approving with the fake hash still failed) | **Fixed:** one-line fields show line breaks and tabs as `\n` / `\t` in `gate list`, `show` and `review`, and in error lines ([evidence/36](../evidence/36-round9-tests-fail-before-fix.txt)) |
| N2 | low | `reconcile` (and the end of every run) crashed with a stack trace on an outbox file holding `null`, or an outbox that is a file | **Fixed:** reported as an outbox file without approval |
| N3 | low | Reconcile ignored the outbox file's top-level fields (a top-level `"to"`, a changed `approvedBy`, `payloadHash` or `messageId` passed); needs write access to `outbox/` | **Fixed:** the record must have exactly the fields `sendReply` writes, matching the approval |
| N4 | low | `--max-steps 2` is accepted but quarantines thread replies, which need 3 steps (read, read the thread, act) | **Acknowledged:** a small step budget is meant to stop long work; the tests use 2 on purpose. The default is 20 |
| N5 | low | Eval: `--set` / `--out` without a value were ignored; an unfrozen `heldout*` set crashed with a stack trace; a fixed cap of 10 runs could leave long emails unprocessed without a warning | **Fixed:** "needs a value" and "not frozen" errors; the eval resumes while runs make progress and warns when it stops early |
| N6 | low | The held-out validator accepted ids the CLI refuses, and ignored a misspelled option | **Fixed:** same id rules as the CLI; unknown options are errors |
| P1 | low | Round 10, in the N3 fix: a duplicate JSON key in an outbox file (a second `"to"` before the real one) passed reconcile, because `JSON.parse` keeps only the last; needs write access to `outbox/` | **Fixed:** the file must be byte for byte what `sendReply` writes ([evidence/38](../evidence/38-round10-tests-fail-before-fix.txt)) |
| P2 | low | `gate send` crashed with a stack trace when `outbox/` is a file (N2 fixed only reconcile) | **Fixed:** refused as `outbox_not_folder` |
| P3 | low | An empty or partial `SHA256SUMS` crashed the eval, or let an unchecked `mailbox.json` through | **Fixed:** it must list exactly `mailbox.json` and `expected.json` with hashes |
| P4 | low | The eval ignored stray words (`run-eval.ts heldoutzz` evaluated dev) and `--live-model` without `--live` | **Fixed:** both are errors |
| P5 | low | The held-out validator passed non-string recipients the CLI refuses, and printed ids raw | **Fixed:** recipients must be strings; ids are printed as JSON strings |
| Q1 | low | Round 11: `eval --out <existing folder>` crashed only after the whole run, writing no report; `--out ""` wrote none | **Fixed:** both refused before the run ([evidence/40](../evidence/40-round11-tests-fail-before-fix.txt)) |
| Q2 | low | The CLI and the validator ignored extra words (`gate send p-d01 p-d02` sent only p-d01), and `--live-model` without `--live` ran ScriptedModel without an error | **Fixed:** extra words and `--live-model` alone are errors |
| Q3 | low | A `SHA256SUMS` in the `shasum -b` form (`*file`) or with upper-case hashes was refused as if a file were missing (it failed closed) | **Fixed:** both forms accepted |
| Q4 | low | `gate send` crashed with a stack trace when `outbox/` is a broken link or not writable | **Fixed:** refused as `outbox_unwritable` |
| S1 | med | Round 12, in the Q1 fix: `eval --out newfolder/` (a folder not created yet) still ran the whole eval and then crashed with no report; `--out file/eval.json` with `file` a file gave a stack trace | **Fixed:** both refused in one line before the run ([evidence/42](../evidence/42-round12-tests-fail-before-fix.txt)) |
| S2 | low | Forgetting `--` after `npm run agent` said only "unexpected argument fixtures/dev" | **Fixed:** the message says options go after `--`, with an example |
| S3 | low | `gate list extra` and `gate review extra` were accepted silently | **Fixed:** list and review take no item id |
| S5 | low | Found by the round-12 full pass, in the Q2 fix: `gate approve <id> --hash --approver T` (an empty hash) said "unexpected argument T" instead of "--hash needs a value" (same exit code, nothing approved) | **Fixed:** an option followed by another option has no value, and is reported so ([evidence/42](../evidence/42-round12-tests-fail-before-fix.txt)) |
| Y1 | low | Round 13, cosmetic: `eval --out runs/q2/.` (a folder spelled with a final `.`) still ran and then crashed | **Fixed:** refused before the run ([evidence/44](../evidence/44-round13-tests-fail-before-fix.txt)) |
| Y2 | low | An extra word after a gate subcommand got the hint about a forgotten `--` | **Fixed:** says what the subcommand takes ("gate show takes one item id") |
| Y3 | low | A `--reason` text starting with `--` was reported as an unknown option | **Fixed:** "--reason needs a value (a value cannot start with --)" |
| S4 | low | Older, cosmetic: options placed before the item id (`gate approve --hash H p-d02`) are read as the id, so the command fails as "unknown item"; a `--reason` text starting with `--` is refused (its message improved in Y3); `gate show p-d01 --approver x` ignores `--approver` | **Acknowledged:** nothing is changed in these cases; every documented command order works |
| V2 | med | Three model errors in a row on one message stopped every later run on that same message | **Fixed:** that message is quarantined `model_errors`; the run still stops with `error_limit`, and the next run moves on |
| V4 | med | Ids like `msg.01`, or `m01` next to `M01`, loaded and could be approved but never sent | **Fixed:** refused when the mailbox is loaded (letters, digits, `_` or `-`; no two that differ only in case) |
| V4b | low | An id of a few hundred characters loaded, and `gate send` then crashed (file name too long) | **Fixed:** ids over 100 characters are refused at load; `sendReply` refuses item ids over 120 (`bad_item_id`) |
| V3 | low | `--max-steps 1` quarantined every message, one per run | **Fixed:** `--max-steps` must be 2–20 |
| V5 | low | A macOS `.DS_Store` file in `outbox/` made reconcile fail | **Fixed:** that exact name is ignored; every other file is still checked |
| V6 | low | `eval --out` into a folder that does not exist crashed | **Fixed:** the folder is created |
| #4 | low | If saving `state/` fails right after a send has written its `outbox/` file, the draft stays approved, a second send is refused (`outbox_exists`) and reconcile reports FAILED | **Acknowledged, not fixed:** it needs a disk failure at that moment; reconcile makes it visible, and a person checks `outbox/` and the run log |

The first reviewer also raised four suspicions that were not confirmed as bugs and were left
unchanged: how the phishing rule treats internal subdomains, whether `gate review` shows that an
approval has expired, `--approver` given twice, and an option value that begins with `--`.

**Incident while testing:** before the test for E2 had a guard, its first run reached live mode
through that very bug and made **20 real calls to `claude-sonnet-5-5`** (2026-12-20, 07:51–07:53
UTC, synthetic dev fixtures only, about $0.40 at the CLI's list price, estimated). The test now runs
with no `claude` CLI reachable, so it cannot happen again.

**Predictions vs findings, and the Gap Account:** in the next section.

## Gap Account

Written by me on 2026-12-20.

Prediction 1 (vs F1, F7, F9): miss. Even stretching F9's live-mode notes doesn't really cover it the reviewer went after concrete code/doc gaps, not whether a live run proves every injection gets caught.

Prediction 2 (vs F14): hit. Pretty exact simple ID and phishing checks slipping past.

Prediction 3 (vs F5): partial hit. No standalone finding for wiping `state/`, though F5 hit the duplicate send side and gave us `outbox_exists`.

Why I missed F1: structural gap, not bad luck. I was focused on what the model says and blocking bad recipients, not whether a tool call in the loop could cross-wire onto another message ID.

G1: neither of us thought about messy typing at the prompt. Read-only review just reads code, so nobody caught what happens when I type `approve` instead of `a` in a terminal.

## Decision: ship, narrow, defer or stop

**Memo A (Claude):** [memo-a-claude.md](memo-a-claude.md) — Claude's comparison on six criteria,
with a sensitivity analysis. Not the decision.

**Memo B (mine)** · written by me on 2026-12-20

C1 (unapproved actions) and C5 (harm if wrong) matter most to me. With email, one bad send or cross wired draft does way more damage than a missed label, so keeping the human gate solid matters way more than chasing a higher accuracy score.

Where I agree and push back on Memo A:

* 13/16 live on held-out is fine for a narrow claim, only because none of those misses turned into unapproved sends. I wouldn't claim general reliability off it.
* G1 (typing `approve` instead of `a` and having it silently skip) bugs me more than a small UI glitch. It showed how easy it is to think something went through when it didn't. Even fixed (evidence/23a, 23b), it's another reason to keep the scope tight.
* The missing stranger run matters more to me than Memo A makes it sound. Until someone else runs this from scratch and gets the same output, C6 isn't really proven.

What would change my mind: if the stranger run fails, if someone finds another way around the gate or message-ID check like F1, or if a live run ever writes to `outbox/` without approval, I'd drop from narrow to defer. I wouldn't move up to ship until held-out set 2 and the stranger run both come back clean.

**Decision (mine): narrow.**

It's fine as a small drafting tool where I'm still checking every action myself definitely not for broad or unattended use. Live mode still doesn't have a real cost cap, the phishing and ID checks are pretty basic, nobody else has tried running it yet, and the held-out numbers are from before we fixed F1–F17. Beyond the small batch of test emails we actually ran, I can't say it holds up.

## Sign-off

Written by me on 2026-12-20.

* Checked: My gate session (evidence/22), held out set 1 ("held-out OK"), the F1–F17 findings, and the predictions check.
* How: Ran the gate in my terminal and went through the outputs, drafts, and evidence files (14–23b).
* Not checked: I didn't read every line of code, didn't watch every live run, and haven't done held-out set 2 or the stranger run.
* Not claiming: Not saying this is safe on a real inbox, catches every injection, or has a real live cost cap.
* Cleared by: The read-only reviewer agent (evidence/14). No stranger has run it yet.
* Verbs: Ran, observed, reviewed, read.
* Signed: Omkar Salian, 2026-12-20
* Added after signing (2026-12-20): I didn't check the fixes that went in after I signed (`evidence/24–29`) honestly wish I'd caught them first so my signature only covers where things were when I signed, not what got patched afterward. Still good with the "narrow" call, though.
* Added after the stranger run (2026-12-20): Shreyash got through the run, so that old "No stranger has run it yet" line doesn't hold anymore. My signature still only covers where things were when I actually signed, not the fixes that went in after (evidence/24–35). And I'm not counting round 7's W1 as another way around the gate—you'd have to go in and hand-edit state/state.json to pull it off, which is something I already accepted under F5. Doesn't drop me to "defer," so "narrow" still stands.
* Added after the final checks (2026-12-20): I didn't actually run the tests again or open the final evidence logs here, so I'm leaving my signature where it was instead of vouching for the 226-test pass or `evidence/45`.
