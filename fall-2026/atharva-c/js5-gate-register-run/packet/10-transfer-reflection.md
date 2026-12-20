# 10 · Transfer reflection and the decision

*See [SIGNOFF.md](../SIGNOFF.md) for what was checked and who cleared what. This page is the decision.*

## The decision (for my own use of this agent)

**My decision (2026-12-11): narrow.**

> I accept narrow — and update the "Not ship" note so it reflects that batch 1 took about 25 minutes to review rather than calling the budget untimed. Twenty-five minutes for 8 postings fits inside the 40-minute budget, so the agent is genuinely useful for pulling live postings and checking basic fields, even though batches 2–3 are still unreviewed and edge cases like citizenship wording, missing pay, and persona binding still need human checks before trusting it broadly.

*The four points below were drafted by Claude and accepted by me; the "Not ship" point was updated on 2026-12-11 at my request.* Use it as a reading list, not as a judgment:

- **Keep:** "these postings are listed and live today, from these three boards, with these pay quotes." That part was re-derived from raw files (151/151 under v1.4) and rechecked (8/8 batch 1) ([08 · Artifact](08-artifact.md) <!-- says: "[C9]" -->).
- **Do not rely on:** whether a role fits me. 3 postings I would reject still reach a batch ([APPROVAL.md, evaluation set](../APPROVAL.md#the-evaluation-set-what-i-found-when-i-tried-to-fool-my-agent) <!-- says: "The gate does not catch these and is not meant to." -->). Also eligibility, which is escalated and never decided. And "not stated" sponsorship, which covers the posting text, not the application form ([JS4 SIGNOFF](../../js4-plan-evidence-memory/SIGNOFF.md#not-checked) <!-- says: "application form" -->).
- **Not ship:** the gate has seen one real approval (batch 1, Dec 7), batches 2–3 are unreviewed, and the 8-item budget has been tried once: batch 1 took about 25 minutes (estimated, not stopwatch-timed), inside the 40 minutes the budget assumed ([APPROVAL.md](../APPROVAL.md) <!-- says: "about 25 minutes, estimated" -->).
- **Not stop:** it caught a real problem my JS4 shortlist had (the citizenship-restricted postings), and it refused every stale or mismatched yes I tried.

## Transfer

*Written by me, 2026-12-11.*

- **Hand to an agent more readily:** Pulling structured job listings across boards, running deterministic policy checks against explicit rules (like stale fingerprints, pause states, and clear citizenship restrictions), and verifying links and claim-graph references before I spend time reading anything manually.
- **Keep doing myself:** Judging actual role fit on borderline postings (especially when a batch forces an all-or-nothing approval), spotting hidden sponsorship or eligibility questions inside application forms, and reviewing security-sensitive verifier changes where filename-only checks or missing persona bindings could slip past the gate.
