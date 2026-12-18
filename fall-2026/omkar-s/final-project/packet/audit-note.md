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

## Review — PENDING
Read-only reviewer run, findings judged genuine or false positive, revise / defend / acknowledge,
and the Gap Account: not done yet.
