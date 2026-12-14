# CLAIMS — claim-to-evidence graph

Every claim the JS5 documents make, with the record it rests on and a quote from that record.
`check_links.py` counts a link as broken when its quote is not found word for word in the target.

## Claims

- CL-01 The seeded evaluation skips at least half the postings.
  Source: [EVAL_REPORT.md](EVAL_REPORT.md)

> Skip rate: 0.75 (6 of 8 postings skipped; threshold 0.50)

- CL-02 An approval stops counting after 72 hours.
  Source: [APPROVAL.md](APPROVAL.md)

> An approval expires 72 hours after the time written next to the approved fingerprint.

- CL-03 The agent never submits an application.
  Source: [REGISTER.md](REGISTER.md)

> 不投遞 — never submits an application.

- CL-04 A person's review is bounded by an attention budget.
  Source: [APPROVAL.md](APPROVAL.md)

> Isaac reviews at most 20 shortlisted postings per approval and spends at most 15 minutes on one approval.

- CL-05 After the controlled failure was fixed, the skip-rate check passes again.
  Source: [failure/PREDICTION.md](failure/PREDICTION.md)

> After the fix, the same `verify.py` run must print `skip-rate: PASS` again.

## Deleted orphan claims

- Original: "The screen generalises to real job boards with the same 75% skip rate."
  Reason: no record supports it; the evaluation set is eight hand-written postings, and
  EVAL_REPORT.md says a full match shows the rules do what they say, not that they generalise.
