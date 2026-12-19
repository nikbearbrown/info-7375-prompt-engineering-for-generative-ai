# TraceCase verification record

**Decision pending.** This is an unsigned, AI-assisted evidence summary for Ashwin to review.
It grants no release authority.

## Observed in the human gate demonstration

Reviewer-01 inspected the price discrepancy in ev-0057 and approved reverting dp-0002 only
as a temporary sandbox mitigation. Reducing the cache lifetime leaves the invalidation
problem unresolved. Changing ev-0055 moved the fingerprint from 1840cf232a7c to
21b4146f54ff. Release refused. After restoration, both cited records verified again.
The second release attempt returned exit 2 because ap-0001 remained spent.
See [the gate record](packet/gates.md) and [the audit history](evidence/approvals/gate-log.jsonl).

## Independent checks and their limits

The assistant verified the frozen file hashes, the four scored reports, offline replay,
the read-only API and console navigation. These checks do not establish that the student
personally ran every command. The model produced zero correct diagnoses across 14 held-out
agent runs, including five abstentions and two runs without answers. Only two of eleven
held-out claims were fully supported. See [the results](eval/FINAL-RESULTS.md).

## Not checked in this review

- Production behavior, real customer data, production rollback and out-of-band configuration changes.
- Generalization to other models or workloads, or agreement between independent human scorers.
- The final recording, its access permissions and the uploaded Canvas archive.
- The latest Docker integration and full browser suite in the independent review environment.
  The original implementation report and this review used different execution environments.

## Student decision

Before submission, replace the pending status with the actual decision to sign or withhold,
the date and the scope reviewed. Add personal checks with the commands or artifacts examined,
any additional unchecked items, the decisions retained by the reviewer, and the reason for
the scope chosen in [the transfer reflection](packet/transfer-reflection.md).
