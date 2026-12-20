## December 17, 2026

Working on: Starting the final project using my existing job-search agent.

What I decided: I decided to continue developing the job-search agent
rather than start a new project. It builds on my October pitch and the
work I completed across JS1–JS5. I want to improve the existing system
instead of starting from scratch.

What I investigated: I reviewed gate.py and approval.py in eng_job_5.
I noticed that Rule 16 rejects production approvals unconditionally.
This appears to prevent the system from completing a real
production-approved shortlist workflow. The instructor also deducted a
mark in JS5 for not demonstrating genuine production approval and
refusal when the posting content changed.

What I learned: Passing tests does not necessarily mean the full
workflow works. I need to verify that a real approval is tied to the
exact shortlist content and that a changed shortlist cannot reuse an
earlier approval.

What I decided to investigate next: I want to use the production
approval limitation as the basis for a controlled-failure experiment.
Before making changes, I need to document what I expect the existing
implementation to do, reproduce the behavior, and determine the safest
correction.

Claude's contribution: Claude identified Rule 16 as a potential gap
and helped explain its relevance to the instructor's feedback. I
independently inspected approval.py to check the behavior.

What I'm still unsure about: Whether the correct solution is to change
Rule 16 itself or introduce an additional verification step that allows
valid production approvals without weakening the existing security
checks.

Next step: Write and commit my controlled-failure prediction before
running the experiment. Then verify the existing behavior, implement a
narrowly scoped correction, and test both valid and invalid approvals.

## December 17, 2026 — Controlled failure

I ran the controlled failure demonstration. My prediction held:
Rule 16 refused the production record because it had no SSH
signature. Rules 0–15 all passed — the fingerprint matched,
timestamps were valid, flags were acknowledged. Only Rule 16
failed, with "production record authenticity cannot be
established."

The independent check (controlled_failure_check.py, no agent/
imports) computed the same fingerprint and reported "signature
would FAIL" for both the unsigned record and the forged one.

What I found interesting: the forged signature case (Case B)
actually called ssh-keygen -Y verify on a fake signature string
and got exit code 255 — "Could not verify signature." That's
a real rejection, not just a missing field check.

The demo proposal used a seeded clock (2026-12-01) so that
stale-evidence rules wouldn't interfere. That's labeled clearly
in the output file.

Next: I need to run --live to get a fresh proposal, then run
agent/approve myself to test the real signing path.

 ## December 17, 2026 — Evaluation set and register

The held-out set has 10 cases frozen before any gate run.
I looked at the labels Claude assigned and spot-checked three:
H03 (sponsorship conflict in text), H05 (keyword-only), and
H10 (negated clearance requirement). They match what I expect
from reading gate.py.

I need to decide on retention periods for REGISTER.md and
whether to port the register tests from eng_job_5.

What I decided: run the held-out set before any tuning,
as a genuine test of the gate's behavior.

## December 17, 2026 — Evaluation and packet

The held-out evaluation passed 10/10. But I need to be honest
about what that means: Claude labeled the cases after reading
gate.py, so 10/10 shows the gate agrees with the spec, not
that it handles genuinely unexpected inputs. My spot-checks
of H03, H05, and H10 are the only independent review I did.
H10 (negated clearance) was the most interesting — "No security
clearance is required" should propose, not skip. That's a trap
the gate handles correctly.

190 tests pass. The register tests now cover the PAUSE file,
write-boundary enforcement, and allowed-signers.txt protection.

What I still need to do personally: write audit-note findings,
write transfer-reflection, run --live, do the real approval,
record the demo, find someone for the stranger run.

## December 17, 2026 — Real approval signed

I ran agent.approve myself in Terminal. I typed my name, the
fingerprint prefix, the decision, and all five flag
acknowledgements. ssh-keygen prompted for my passphrase.

The independent check (controlled_failure_check.py, no agent/
imports) passed every rule including Rule 16:
"Good final-project-approval signature for author with ED25519
key SHA256:QH5s4y7..."

This closes Limit 3 from audit-note.md. The production approval
workflow is now verified end-to-end: I personally approved,
signed, and independently confirmed a real record.

Note: the proposal uses synthetic liveness (labeled clearly)
because the real live run failed due to SSL certificate issues
on my Mac (Anaconda Python missing CA certs). This is a known
limitation documented in evidence.md.

## December 19, 2026 — Full end-to-end approval verified

Ran the complete production workflow:
1. python3 -m agent.loop --live — 47 real requests, 46 skipped,
   1 escalated, 0 proposed (all content-passing Stripe postings
   are now gone from the boards)
2. python3 -m agent.approve — typed my name, fingerprint prefix,
   decision, and all five flags. SSH key passphrase prompted.
   Signature verified against allowed-signers.txt.
3. controlled_failure_check.py — every rule passed independently,
   including Rule 16 with real ssh-keygen -Y verify
4. python3 -m agent.supervised_run — effective: approve,
   shortlist written with both postings

This closes Limit 3 from audit-note.md. The production approval
workflow is now verified end-to-end with my real SSH key.

The proposal uses synthetic liveness because the real live run
found all content-passing postings gone. This is documented
and labeled clearly.