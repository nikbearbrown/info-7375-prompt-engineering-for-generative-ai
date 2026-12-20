# 01 · Brief

**Next in the chain:** [02 data-boundary](02-data-boundary.md) · Packet index: [README](../README.md#the-packet)

## The need
During a backend incident, the on-call engineer's first question is *where do I look first?* Logs are noisy, and
the loudest errors are often symptoms (a gateway reporting that an upstream failed), not the cause (a locked
table, a wrong host, an exhausted pool). Cite-the-Line reads one incident log and proposes **one likely cause
with the exact line numbers that prove it**, or says **"not enough evidence."** It never acts on the system.

## Who owns it, who is affected
- **Owner:** Pavan Majji (builder and reviewer for this course project).
- **User:** a backend engineer on call (DECISIONS 1, [DECISIONS.md](../DECISIONS.md)).
- **Affected:** the people whose incidents it reads. Here, nobody real: every log comes from a synthetic
  service built for this project ([02 data-boundary](02-data-boundary.md)).

## What success looks like (set before any model ran)
- On held-out incidents, the cause is right **and** the cited lines include a decisive line, not only symptoms
  (DECISIONS 8, the professor's acceptance check).
- On ablated twins (cause lines removed), it answers `insufficient_evidence`.
- It beats a keyword baseline scored by the same checker.
- Every doubtful answer (abstention, checker failure, disagreement) reaches a person at a gate bound to what
  that person saw ([05 gates](05-gates.md)).

## What it is not for
- Not a remediation tool: no restarts, rollbacks, config changes, or network calls (DECISIONS 2).
- Not an autonomous incident responder: a person decides.
- Not validated on production logs, other services, or other message formats ([09 audit-note](09-audit-note.md#gap-account)).

## What would make it inappropriate
- Using it on real logs that contain personal or customer data without a data review: in v1 the whole log, and
  in v2 every line it reads, is sent to the model provider through Claude Code ([03 action-surface](03-action-surface.md)).
- Treating three agreeing runs as proof. Agreement is not correctness: on dev, v1 was wrong 3/3 on dev-07, and
  agreeing runs are not flagged ([09 audit-note](09-audit-note.md#gap-account)).
- Logs longer than v2 can read: 10 tool calls × 40 lines is a hard ceiling of 400 lines, and the longest tested
  log had 108 lines.
