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

**My judgment of each finding (genuine / false positive; revise / defend / acknowledge): PENDING.**
**Predictions vs findings, and the Gap Account: PENDING.**
