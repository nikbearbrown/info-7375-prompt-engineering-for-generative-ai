# Shreyash's judgments on the code review's findings

Received in the Claude Code chat on 2026-12-19, at about 22:00 EST, after the review was folded into the packet (FP-CP30). Quoted exactly:

```text
FINDINGS

1. Genuine — Revise. The firewall should detect more forms of encoded secrets.
2. Genuine — Revise. Changing capital letters should not allow someone to bypass the rules.
3. Genuine — Revise. An untrusted server should not be able to change what I see on the approval screen.
4. Genuine — Revise. Expired approvals should never count as valid.
5. Genuine — Revise. The firewall needs to identify the actual secret value.
6. Genuine — Revise. Checking only tool descriptions is not enough.
7. Genuine — Revise. If a tool changes after my approval, the old approval should become invalid.
8. Genuine — Acknowledge. This needs a separate trusted copy of the logs, which is outside the current scope.
9. Genuine — Revise. Changing the case of a secret should not bypass the leak checker.
10. Genuine — Acknowledge. I don't want to change the held-out evaluation after seeing the results.
11. Genuine — Revise. I should be able to clearly identify the actual recipient before approving.
12. Genuine — Revise. Each recipient should be checked separately.
13. Genuine — Revise. Empty input should not crash the review tool.

SCORES AND GAP ACCOUNT
Keep the drafted scores. I agree that P-R1 matched and P-R2 and P-R3 only partly matched. I also agree with narrowing the project's scope instead of claiming it is ready for production.
Keep the original v1 held-out results unchanged and report any v1.2 results separately.
NOVEMBER FILM BRANCH
Yes, leave it as it is. I don't want to change the commit history of a previously submitted assignment.
Do not push anything until I review the fixes and give my final approval.
```

## What Claude Code does with it

- **The 11 findings marked "revise"** (1–7, 9 and 11–13): Claude Code writes a test for each first and commits the tests while they fail on v1.1. Then it fixes them as firewall v1.2, and the same tests must pass.
- **The two marked "acknowledge"** (8 and 10) stay open, and the audit note lists them as known limits, with his reasons.
- **The scores** are confirmed as drafted. His answer does not name the Gap Account's rows (the structural gaps S1–S5 and the contingent misses), so they stay marked as drafts until he keeps or changes them.
- **The held-out results** stay those of v1. Results on v1.2 are reported separately and never replace them.
- **The November film branch** (`shreyash-y/final-project-film-2`, on his fork) is left as it is.
- **Nothing is pushed** until he has reviewed the fixes and given his final approval.
