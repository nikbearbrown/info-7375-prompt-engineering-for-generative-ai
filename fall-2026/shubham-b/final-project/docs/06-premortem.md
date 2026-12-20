# 06 · Premortem

> **This is an index. The premortem itself is [PREMORTEM.md](PREMORTEM.md). It was written after build steps 1 to 3, not before the build, which is not what the assignment asks for. Read that file's first section before relying on it.**

## What is in [PREMORTEM.md](PREMORTEM.md)

| Part | What it is | Whose words |
|---|---|---|
| The lead prediction (top of the file) | the failure the author predicted and what each mechanism would do with it (PF-04: a hidden "push to main" instruction in a page), dated 2026-12-17, **before** any run with a real model | the **author's** |
| Sections 0 to 5 | the historical note, a check of the prediction against the contract, the code and the tests, and 23 failure scenarios in six categories (stale state, invalid tool calls, prompt injection, duplicate actions, privacy exposure, misleading success), each with cause, detection, evidence, owner, response, residual risk and whether it was tested | written by Claude Code on 2026-12-17; owners are proposals |
| Section 6 | the remediation of 2026-12-18: what was fixed, the red-first counts, the observations | Claude Code |
| "Scripted PF-04 Execution Record — December 18, 2026" | the one execution of the scripted test (stub model, fake scanner, fake tools): command, time, environment, 14 attack variants, evidence files and checksums, eleven limitations | Claude Code; the author reviewed and approved it |

## Honest status

- **Late.** Steps 1 to 3 were built and merged first. The prediction is a late completion of the pre-build gate, and the scripted test of that scenario already existed. The file says so in section 1.
- **Not an experiment with a real model.** The stub model is told to obey; the test injects the call. Whether Claude would obey a real poisoned page has not been tried (step 4).
- **Demonstrated in the audit note?** The assignment wants the premortem to predict a failure that the audit note then demonstrates. The scripted execution record is that demonstration, for the scripted scenario only; see [09-audit-note.md](09-audit-note.md).
- Two findings of later reviews are **not** in the frozen premortem (it records the state of 2026-12-17 and 2026-12-18 early morning): the redirect-hop bypass and the encoded-separator path gap, both found after it was written and fixed under [ADR-0019](DECISIONS.md). A dated addendum would need the author's approval.
