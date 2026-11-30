# Sign-off: Job-Search Agent 4

> **Authorship note:** The decisions, judgments, and predictions in this section are mine. I used ChatGPT to help organize and revise some of the wording. See `SOURCES.md` for the AI assistance disclosure.

*Text below typed by me in chat 2026-11-30 (my second version, replacing the first), copied unedited. Claude Code
wrote only the original prompts (2026-11-26). Signature: mine, added only after I reviewed the whole document.*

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
              4. Liveness coverage: Approximately 1,230 remembered postings were never checked for current liveness.
                 The live-check results therefore do not establish that all remembered postings are still available.
              5. New-posting detection: The original checks did not catch the R2 failure in which previously known
                 postings could be classified as new after a board failure. The issue was identified through review
                 and reproduction, rather than caught by the existing automated checks.

Not claiming: I am not claiming that all remembered postings are live, that the quote and location checks are fully
              accurate, or that the agent catches every incorrect new-posting claim. The evidence demonstrates the
              behavior observed in the recorded runs and my own checks, with the limitations listed above.

Signed or withheld: **[ARUNDHATI]** (name, date)
```

## Driver's seat

*Rows 1, 2, 3 and 5 typed by me in chat 2026-11-30, copied unedited. Pointer column and the last row are still mine to fill.*

| Work | Who did it | Why | pointer **[ARUNDHATI]** |
|---|---|---|---|
| Plan and filter decisions | Me | I made the decisions about the agent's rules and limits. | |
| Review and code assistance | Claude | Claude helped review the implementation and identify failure cases. | |
| R1 and R2 reproduction checks | Me | I ran both commands and inspected the actual outputs. | `evidence/review/02-my-checks.md` |
| Remaining implementation and test runs | **[ARUNDHATI]** | **[ARUNDHATI]** | `evidence/runs/` |
| Final evidence review and sign-off | Me | I am responsible for checking the evidence and deciding what I can claim. | |
| Deciding which check counts as independent (required by the brief) | Me | **[ARUNDHATI]** why this stays mine | `evidence/EVIDENCE-MATRIX.md` |
