# Brief — WorthLoop

**Author:** Prasad Shinde
**Date:** 2026-12-18

## The need

Job seekers spend considerable time reviewing postings that may
not match their qualifications, preferred roles or location.
Automating applications without careful review can introduce
another problem: incorrect or unsupported claims being sent
to employers.

WorthLoop addresses this problem by watching public job boards,
identifying new postings, evaluating them against one fictional
persona's criteria, and preparing evidence-backed application
packets that require human approval.

Its purpose is not to maximize application volume. It is to
help a person make a more informed decision about whether a
posting is worth pursuing.

## Ownership and affected people

I own the project's rules, permissions and approval decisions.
Claude Code assists with implementation, but cannot authorize
an application packet on my behalf.

The system is designed around Alex Rivera, a fictional job
seeker. Real job seekers, employers, job-board providers and
reviewers are the people who could be affected by a real
deployment.

The current prototype does not use a real applicant's résumé
or submit anything to an employer.

Ownership, privacy boundaries and how people can contest a
result are described in [REGISTER.md](../REGISTER.md), especially
§2 and §4.

## What success looks like

- Detect new postings without repeatedly presenting previously
  seen postings as new.
- Provide evidence for each decision and distinguish supported
  claims from uncertainty.
- Respect the agent's permission policy and stop conditions.
- Evaluate the filtering approach against a sealed held-out
  set, reporting misses and wrong keeps honestly.
- Bind human approval to the exact bytes of the reviewed
  packet.
- Block a handoff when the packet changes after approval or
  lacks a valid approval.
- Allow an independent reviewer to reproduce the verification
  from documented instructions.

The results and limitations are recorded in the
[README](../README.md), [held-out evaluation](../eval/final/report.md),
[development pair evaluation](../eval/pair/report.md) and
[stranger run](../STRANGER-RUN.md).

Passing the technical checks does not establish that WorthLoop
reliably identifies suitable jobs.

## How the project evolved

My October pitch, GistGap, focused on checking whether what a
person sees when approving an agent's payment matches the terms
they actually authorize.

I carried that principle into job applications, where reviewing
the exact content before authorizing it is equally important.
WorthLoop applies the idea through a human approval tied to
the packet's SHA-256 fingerprint.

The change from GistGap to WorthLoop is explained in the
[README](../README.md).

## Related work

My November film research examined automated application tools,
open-source job-scoring agents such as career-ops, and approval
mechanisms from agent-payment research.

These approaches informed two aspects of WorthLoop: evaluating
postings before preparing applications, and binding approval
to the content actually reviewed.

The research and its qualifications are documented in the
[film appendix](../../final-film-job-search-agent/APPENDIX.md)
in the full course repository. I did not conduct a comparative
benchmark against those tools, so I do not claim WorthLoop
outperforms them.

## What WorthLoop is not for

WorthLoop is not an autonomous application service, a hiring
decision system or a production-ready recruitment platform.

It does not submit applications, send messages, infer work
authorization or invent applicant experience. The scope is
limited to one synthetic persona, selected public job boards,
local evidence, human approval and local packet handoff.

## When it would be inappropriate

I would not use this prototype for real applicant data,
unsupervised application submission, or decisions where an
incorrect claim could materially harm a person.

Expanding it to those uses would require additional privacy
controls, representative evaluation, appropriate authorization
and further verification.

The governing scope and exclusions are recorded in
[FINAL_CONTRACT.md](../FINAL_CONTRACT.md).
Next: [Data boundary](data-boundary.md).