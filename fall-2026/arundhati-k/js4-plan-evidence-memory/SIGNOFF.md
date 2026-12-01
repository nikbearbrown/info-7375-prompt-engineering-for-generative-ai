# Sign-off: Job-Search Agent 4

> **Authorship note:** The decisions, judgments, and predictions in this section are mine. I used ChatGPT to help organize and revise some of the wording. See `SOURCES.md` for the AI assistance disclosure.

*Text below typed by me in chat 2026-11-30 (my second version, replacing the first), copied unedited. Claude Code
wrote only the original prompts (2026-11-26). Signature: mine, typed by me in chat on 2026-11-30 after reviewing the whole document.*

```text
Sign-off — Job-Search Agent 4

Checked:      I checked the planning decisions and review responses, my R1 and R2 reproduction results, the
              premortem prediction against its recorded trigger results, the November 30 live-check evidence, and
              the evidence matrix. I also reviewed the documented limitations and the AI assistance disclosure.

How:          I personally ran the R1 and R2 reproduction commands in temporary copies of the project and inspected
              their outputs. I also opened the Stripe API endpoint for stripe:8170920 in my browser on November 30,
              2026. It returned {"status":404,"error":"Job not found"}. The implementation runs and other recorded
              tests were executed by Claude Code, as documented in SOURCES.md. I reviewed their recorded outputs
              separately from the checks I ran myself.

Not checked:  1. Quote-check false alarms: I did not resolve the 37 quote-check failures identified in FINDINGS.md.
                 They appear to be false alarms, but I have not individually verified and corrected all of them.
              2. Remote versus hybrid classification: I did not fully validate how the agent distinguishes remote
                 roles from hybrid roles. This remains an area where the classification may be inaccurate.
              3. Posting text as untrusted data: The behavior where posting text is treated as data rather than
                 instructions was demonstrated only in a hand-made test. I did not test it against a broader set of
                 real or adversarial postings.
              4. Liveness coverage: 1,261 of 1,281 remembered postings were never liveness-checked.
                 The live-check results therefore do not establish that all remembered postings are still available.
              5. New-posting detection: The original checks did not catch the R2 failure in which previously known
                 postings could be classified as new after a board failure. The issue was identified through review
                 and reproduction, rather than caught by the existing automated checks.

Not claiming: I am not claiming that all remembered postings are live, that the quote and location checks are fully
              accurate, or that the agent catches every incorrect new-posting claim. The evidence demonstrates the
              behavior observed in the recorded runs and my own checks, with the limitations listed above.

Signed or withheld: Signed — Arundhati Kandelkar 30/11/2026
```

*Added after signing, typed by me in chat 2026-11-30, copied unedited. The signature and its date above are unchanged.*

**Post-signing update — November 30, 2026:** C-SILENT and C-MENTIONS were added after I signed this document. I reviewed the recorded results for runs 11a and 11b, including the finding that 40 of 50 sponsorship-mention claims were incorrect. These checks extend the evidence reviewed at signing; they do not change the scope of my original sign-off.

**Also not checked (added after signing):** I did not independently review the terms of use for each job-board source. The project used public posting endpoints, but I am not claiming that I verified each site's terms or confirmed that every aspect of the collection process complies with them.

## Driver's seat

*All "Who" and "Why" cells typed by me in chat 2026-11-30, copied unedited. The Evidence pointer column was filled
by Claude at my request (file paths and commits only).*

| Work | Who did it | Why | Evidence pointer |
|---|---|---|---|
| Plan, rules and limits | Me | I made the decisions about the agent's rules and limits. | `PLAN.md` §2–7; gate commit `e399cdc9` |
| Review and code assistance | Claude | Claude helped review the implementation and identify failure cases. | `evidence/review/01-claude-first-review.md`; code commit `e2f746b3`; `SOURCES.md` |
| R1 and R2 reproduction checks | Me | I ran both commands and inspected the actual outputs. | `evidence/review/02-my-checks.md` |
| Remaining implementation and test runs | Claude Code, at my go-ahead. | Claude Code executed runs 01–10 and saved the outputs. I reviewed the recorded results and compared the relevant findings with my own R1 and R2 reproduction checks and browser verification. I am distinguishing execution by Claude Code from the checks I personally performed. | `evidence/runs/01`–`10-*.txt`, `evidence/runs/FINDINGS.md`; run commit `dc6429bd` |
| Final evidence review and sign-off | Me | I am responsible for checking the evidence and deciding what I can claim. | `SIGNOFF.md` (this file) |
| Deciding which check counts as independent | Me | Claude Code and ChatGPT can explain how the checks work, but deciding whether their evidence is genuinely independent requires my judgment. I am responsible for explaining what the agreement between checks actually proves and what limitations remain. | `evidence/EVIDENCE-MATRIX.md` (independence column); `FRICTIONAL.md` Entry 4; commit `45fe3477` |
