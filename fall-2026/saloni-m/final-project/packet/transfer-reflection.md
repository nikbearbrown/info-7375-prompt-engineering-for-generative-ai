# 10. Transfer reflection

prev: [audit note](audit-note.md) · back to [brief](brief.md)

## What I will hand to an agent more readily

I would be more comfortable delegating bounded, reversible research tasks: collecting public job postings, extracting structured fields, organizing evidence, identifying missing information, and preparing a shortlist for review. I would still require source links, timestamps, explicit uncertainty, and a human approval step before any external action.

## What I will keep practising myself

I will keep practising evaluation design, especially genuinely isolated held-out testing, independent label validation, and preserving reproducible evidence. I also want to improve my ability to distinguish a technically passing implementation from a system that is trustworthy enough to use in the real world. The held-out FAIL and audit-trail gap reinforced that passing unit tests is not the same as demonstrating operational reliability.

## The decision: ship, narrow, defer, or stop

Decision: Narrow

I choose to narrow the project rather than ship it as an autonomous job-screening system. The implementation demonstrates a useful agentic workflow: it gathers public job-posting information, applies explicit screening rules, records decisions, stops within defined limits, and requires human approval before taking consequential actions.

However, the held-out evaluation failed its required agreement thresholds, and it was not fully blind because the labels were visible to Claude. The system also has known liveness, sponsorship-classification, hiring-lag, and label-quality limitations. The live approval of five Network First recommendations was an approval for further human review and outreach only; it was not evidence that the system passed evaluation or that its recommendations were independently validated.

I would retain the system as a research prototype that produces a reviewable shortlist. A person must verify each posting, assess sponsorship and eligibility, and decide whether to apply. The system must not submit applications, contact employers, or make immigration-related decisions autonomously.
