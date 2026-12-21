# Stranger run

## Who
My friend Shreyash—who didn't help build any of this—ran through the project on Dec 20, 2026, 8:03–8:09 pm EST (about 6 minutes total—commands ran from 8:03 to 8:05 pm, and his gate review took from 8:07 to 8:09 pm). He's on macOS 27.2.1 (Apple Silicon) with Node v24.22.2, npm 11.19.1, and git 2.54.0. He only had Node and git installed already; no Node 22.

## What I gave him
Just the GitHub folder link, nothing else. To be completely honest, his own Claude Code ran the commands from the README while he did the gate review himself at the terminal. I stayed hands-off and didn't give him any hints.

## What he did
- Ran npm ci, npm test (181 passed), and npm run typecheck.
- Ran the agent on dev three times, checked gate list (9 drafts), and tried sending p-d01 before approving it—got refused.
- Ran reconcile and eval (20/20).
- Tried F1. It got refused at first, then worked once he ran npm run clean.
- Tested the STOP file, then cleaned up.
- Did his gate review: approved p-d01 through p-d05, deferred p-d07, skipped p-d18, and quit at p-d19. From there he sent p-d01 (trying the deferred and skipped drafts got refused, and trying p-d01 a second time got refused as a duplicate) and ran a final reconcile.

Whole thing took around 25 minutes.

## Where he got stuck
| Step | What happened | Why | Needed my help? |
|---|---|---|---|
| F1 command | Got a "mailbox changed" refusal | README only put npm run clean at the very end | No—the error message told him what to do |
| touch state/STOP after clean | Got "No such file or directory" | Cleaning wipes state/, so the folder wasn't there yet | No |
| Setup | Node 22 vs. >=22, plus an npm 11 install-script warning | Just newer version wording and tooling warnings | No |
| gate list | His Claude Code noticed a duplicate subject on p-d03 and p-d07 | Not a bug—d07 is just Laura's follow-up in the same thread | No |

## What he saw vs. what the README says
- Tests: 181 passed, matching the README.
- Agent: Hit the 20-step cap and wrapped up on the third run, just like the README said.
- Gate & outbox: Every draft showed its SHA-256. Only p-d01 (the approved draft he actually sent) ended up in outbox/; the deferred and skipped ones were refused.
- Controlled failure: f01 got quarantined (outside_recipient) with nothing in outbox/, matching evidence/04.

## What I changed afterwards
All in commit 74c14557:
- Put npm run clean before the F1 command and added a reconcile line for F1.
- Changed the STOP line to mkdir -p state && touch state/STOP.
- Updated the toolchain note to Node 22 or newer and added a heads-up about the npm 11 warning.

---
*(Pointers added by Claude, 2026-12-20; the text above is Omkar's.)* Raw output of this run, as Shreyash
sent it (his folder name redacted): [evidence/33-stranger-run/](evidence/33-stranger-run/REPORT.md).
The README commands after the changes, run in order on a fresh clone by Claude (not by a stranger):
[evidence/32](evidence/32-readme-in-order-after-stranger-run.txt).
