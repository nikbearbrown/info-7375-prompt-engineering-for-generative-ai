# Verdict rules — draft 4

**Lavanya R · written 2026-12-14, before any code existed.** Two fixes after [draft 3](2026-12-14-rules-and-premortem-draft3.md): the verdict order sent placeholders to blocked before fail, and "confirmed" was not defined. Drafts 1–3 stay unchanged.

1. Blocked applies only when the README gives a complete instruction but the runner or an outside dependency prevents execution; a literal placeholder is an incomplete README instruction, so it is fail.
2. A defect is confirmed when evidence tied to the README line shows its instruction is incomplete or contradicts the observed result. Claude judges whether the README caused the problem, and the code verifies that the cited command, expected text, and receipt evidence actually match.

Signal lists (warning signals, network failure signals): to be drafted by me, then checked against real fixture output.
