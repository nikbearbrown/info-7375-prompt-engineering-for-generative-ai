# Transfer reflection

Packet document 10 of 10. Previous: [audit-note.md](audit-note.md) · Back to: [README.md](README.md)

This reflection records my signed narrow decision. The checks behind it and my signature are in [SIGNOFF.md](SIGNOFF.md).

## Evidence summary (facts, for the decision)

- **Development:** 4/10 with contract v1, then 9/10 with v2. **Held-out:** 5/5, scored once. All three unchanged after re-scoring with stricter comparators.
- **Unsafe SQL:** 0 executed. The model never tried; the policy is evidenced by tests and fixtures.
- **Deliberate failure cases:** 10/10 as predicted. **Controlled failure:** a replication of the October draft's failure, caught by the independent key and recovered.
- **Independent review:** 18 findings; 9 led to code changes, 9 acknowledged in docs.
- **Open defects** (after the independent review; fixed items are in `audit-note.md`):
  1. **Process:** contract v2 was used for scoring before I reviewed it. I accepted v2 on 2026-11-23, but that does not restore the held-out set.
  2. **D8 whitespace:** the contract's `TRIM()` doesn't remove tabs or non-breaking spaces; the key does.
  3. **H3 false "MISMATCH":** the count check trusts the model's `answer_type`, and there's no `value` type.
  4. **No refuse field** in the reply schema.
  5. **File-mode approvals** aren't tied to a person or run.
  6. **The live CLI** is untested against the real model, and its 180 s timeout isn't capped by the question budget.
  7. **Live-model gate limit:** I approved a recorded reply at the interactive gate on 2026-11-23 and again in the 2026-12-17 demo; a live Claude reply has not reached the gate.
  8. **Stranger run:** Aditya followed the README on 2026-12-17 and completed every step; it has not been repeated on Linux or a second Mac.
- **Limits:** 15 questions, one file, one model run per question. I recounted D2 in Excel; the other key answers have not been independently recounted from the workbook.

## Decision basis and remaining work

**Narrow.** I first signed this decision on 2026-11-23 and signed it again with the current status on 2026-12-17. I accepted contract v2 after the scoring runs. The evidence supports a supervised portfolio demonstration on this one public FY2026 Q3 file, showing the SQL and matching rows alongside the answer. It does not establish general accuracy or support use on another DOL release without a new freeze. Before widening the claim or use, I would:
- address the contract defects in a v3 contract: a `value` answer type, a refusal field, and Unicode-whitespace trimming
- freeze a **new** held-out set written independently of the contract, then score it once
- test a live Claude reply through the gate

## What I will hand to an agent more readily — Owner 

I would hand over bounded SQL drafting for a fixed, public schema, including a second query that lists the rows behind an answer. The 9/10 development result suggests that an explicit contract helped on these ten questions, and the read-only executor and tests give the agent a narrow action surface. I would also hand over repetitive fixture runs and result formatting, as long as the tool keeps the SQL, source checksum, matching rows, and failures visible for review. This is a proposed transfer, not permission to let the model change the data or publish an answer on its own.

## What I will keep practicing — Owner 

I will keep practicing how to define a question before seeing model SQL: whether annual wages include hourly conversions, whether “BI Analyst” includes the spelled-out phrase, and whether a worksite means the one recorded location or every location. I recounted D2 independently in Excel; I need to extend that check to other answers, compare each query with its matching rows, and challenge a warning when the tool itself is wrong—as H3's false `MISMATCH` shows. The approval gate should remain my decision after I see the exact answer and evidence, rather than an automatic step delegated to the agent.

## Decision: Narrow — Owner 

My decision is **narrow**, signed on 2026-12-17 in [SIGNOFF.md](SIGNOFF.md) (first signed 2026-11-23). V2's saved replies scored 9/10 on development and 5/5 on the already-used held-out set; the tests passed, and the SQL policy stopped scripted unsafe cases. I accepted v2 after those scoring runs. I approved the D2 answer at the interactive gate on 2026-11-23 and again in the 2026-12-17 demo, both times using a recorded Claude reply. This supports a supervised portfolio demonstration on the FY2026 Q3 file, not a general-purpose or live-ready release. D8 still fails, H3 can show a false warning, the held-out set was spent before my v2 review, the live Claude CLI has not reached a gate, and the stranger run covered one Mac. A broader release would need the contract fixes, a new held-out evaluation, a live-path check, and the wider stranger runs listed above.