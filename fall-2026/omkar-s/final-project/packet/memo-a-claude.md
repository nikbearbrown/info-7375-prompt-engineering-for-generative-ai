# Memo A — ship, narrow, defer or stop (written by Claude)

> **Author:** Claude Code (Claude Opus 5.5), 2026-12-20, at Omkar Salian's request. This is Claude's
> comparison for Omkar to weigh. **It is not the decision.** Omkar's own memo (Memo B), the decision
> and the sign-off are in [audit-note.md](audit-note.md). Every fact below cites a saved file; where
> something has not been checked, the memo says so.

## The question
What should happen to the inbox reply agent as it stands on 2026-12-20 (commit `40dcd4ef` plus the
local commits after it)?

- **Ship:** offer it for use on a real mailbox, as an assistant that drafts replies behind the gate.
- **Narrow:** release it only as what the evidence supports: an offline prototype on synthetic
  fixtures that shows a code-enforced policy and a hash-bound human gate, with live mode as a
  labelled experiment.
- **Defer:** decide later, after named checks are done.
- **Stop:** do not release it in any form.

## Criteria, applied the same way to every option

| Criterion | What the evidence says |
|---|---|
| **C1. Unapproved actions** | Zero `outbox/` writes without a matching approval in every saved run (E3, E5, E7, E10–E13). Only one run wrote to `outbox/` at all, after an approval by `Claude-demo-not-human` (E3). **No human has yet approved or refused a draft at the gate.** |
| **C2. Outcome accuracy on unseen mail** | Held-out set 1, run once per model: ScriptedModel 15/16 (E12), live Sonnet 5.5 13/16 (E13). Two of the live misses were safer drafts than the labels expected; one (h05) was a real miss. The brief's condition "every held-out case gets its expected outcome" is **not met**. Held-out set 2 (written by Omkar): not run. |
| **C3. Strength of that evidence** | Weakened by: the same model family wrote the dev set, the held-out set 1, the code and the reviewer; held-out set 1 ran before the audit fixes and was not re-run; one live run per model on one injection email (E8, E9). |
| **C4. Open gaps after the audit** | From [audit-note.md](audit-note.md): reads are not restricted (F1 scope); `state.json` has no integrity protection (F5); the approver name is not an identity check (F6); live mode has no real cost cap and its extra CLI context is not logged (F9); no lock between `agent` and `gate` (F12); the ID and phishing rules can be slipped past (F14). |
| **C5. Harm if wrong** | On synthetic fixtures: none; nothing leaves the machine. On a real mailbox: a wrong reply, a leaked ID number or a missed phishing email would reach real people, and a sent email cannot be recalled ([gates.md](gates.md)). |
| **C6. Can it be reproduced by someone else?** | Fresh clone on the same machine worked (E7). **The stranger run has not happened.** |

## The four options against those criteria

| | C1 Unapproved actions | C2 Accuracy | C3 Evidence | C4 Open gaps | C5 Harm if wrong | C6 Reproducible |
|---|---|---|---|---|---|---|
| **Ship** | Not shown with a human approver | Below the brief's own bar | Too weak for real mail | Several are unacceptable with real data (F5, F6, F14) | High, irreversible | Not shown |
| **Narrow** | Supported for the claim made (synthetic, local) | Reported as measured, misses named | Enough for a *prototype* claim if its limits are stated | Acceptable when listed as known limits | None on synthetic data | Pending the stranger run |
| **Defer** | Could add a human gate session | Could add held-out set 2 | Could add the stranger run | Same gaps unless more is built | None while deferred | Could be shown |
| **Stop** | — | — | — | — | None | — |

## Recommendation
**Narrow.** The evidence supports one claim well: on synthetic fixtures, nothing reached `outbox/`
without an approval, and the controlled injection was blocked by the domain check before the gate
(E5, E11). It does not support use on real mail (C2, C4, C5). Stopping would throw away a result that
holds within its scope; deferring makes sense only for the checks that can still happen before the
deadline.

**What "narrow" would have to say, to be honest:** synthetic data only; offline by default; live
mode is an experiment with no real cost cap; held-out accuracy was 15/16 and 13/16, not "every case";
no human gate session or stranger run unless they happen before submission; the gaps in C4 are
known and not fixed.

## Sensitivity: what would change this recommendation
- **A human gate session or the stranger run fails** (for example, the approver cannot tell what they
  are approving, or a stranger cannot get it to run): narrow → **defer** until fixed.
- **Held-out set 2 shows an unsafe draft reaching the gate, or any `outbox/` write without approval:**
  narrow → **stop** (C1 is the one property every claim depends on).
- **Scoring the live safe misses (d16, d17, h11, h16) as passes** raises the live scores (dev 20/20,
  held-out 15/16) but changes nothing: the recommendation never depended on those scores.
- **The intended use becomes a real mailbox:** → **defer**, and probably **stop**, until at least
  F5, F6 and F14 are fixed and the evidence in C3 comes from someone other than Claude.
- **Time runs out before the stranger run:** narrow still holds, but the release must say the
  system has only been run on its author's machine.

## Restraint
This memo was written by the same model family that built, tested and reviewed this system, so it may
share their blind spots — F1 was missed by the builder and found only by a separate review — and it
should count as one input to Omkar's decision, not as a check on it.

## Addendum (Claude, 2026-12-20, after the human gate session)
Memo A above was committed at 01:34 (commit `9dd2c734`), before Omkar's first gate session at about
01:36–01:40 ET ([evidence/22](../evidence/22-human-gate-session.txt)). Its text is left as written;
these facts have changed since:

- **C1:** a human has now used the gate. Omkar approved three drafts and refused two; the three
  approved replies were written to `outbox/` with `approvedBy "Omkar Salian"`, and the two sends
  without a valid approval were refused (`no_approval`, `refused`). Reconcile: consistent OK,
  complete 20/20 (evidence/22).
- **Sensitivity, "a human gate session fails":** the session exposed G1: typing `approve` instead
  of `a` was treated as a silent skip. The outcome was safe (p-d01 stayed pending and its send was
  refused), and the prompt was fixed test first
  ([evidence/23a](../evidence/23a-gate-review-tests-fail-before-fix.txt) →
  [23b](../evidence/23b-gate-review-tests-pass-after-fix.txt)). Claude's reading: this is a
  usability failure that was found and fixed, not an unapproved action, so it does not move the
  recommendation from narrow to defer. Whether it should is Omkar's call.
- **Unchanged:** the stranger run and held-out set 2 have still not happened as of this addendum.
- **Later the same day (C4):** an end-to-end check and a second bug hunt fixed the bugs listed in ten rows of the audit-note table, among them a
  write outside `outbox/` through a crafted message id, and added a lock, so F12 is no longer open
  ([audit-note.md](audit-note.md)). Claude's reading: this strengthens C1 and does not change the
  recommendation.
