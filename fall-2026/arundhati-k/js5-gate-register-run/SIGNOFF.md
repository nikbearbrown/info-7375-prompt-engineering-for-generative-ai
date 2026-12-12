# Sign-off — Job-Search Agent 5

> All mine. Pointers to the evidence are in [CLAIM-GRAPH.md](CLAIM-GRAPH.md "recomputed") and [packet/gates.md](packet/gates.md "tested by").
> Facts I can cite: tests named in `evidence/logs/03`, `07`; runs in `evidence/runs/`; decisions in `approvals/approvals.jsonl`.

> **Facts gathered by Claude (2026-12-12) to help fill this in — not the sign-off itself.**
> Who wrote what: every test in `tests/` was **written by Claude**, not by Arundhati. They were written before the code
> they test (logs `02`, `05`, `08` show them failing first), and all 64 pass in log `09`.
>
> | property | test class / record | log |
> |---|---|---|
> | changing anything in a proposal voids the old approval | `test_gate.Fingerprint` | 02 → 03 |
> | owner only, 24h expiry, typed prefix | `test_gate.Predicate` | 02 → 03 |
> | approved but gone → blocked | `test_gate.LiveAtActTime`; real run `runs/02` (8421434 404) | 03 |
> | refuse / escalate / defer rules | `test_gate.Triage`, `AfterReviewTriage` | 03, 09 |
> | 10 per sitting | `test_gate.Budget` | 03 |
> | posting text changed / unofficial URL → blocked (review F1, F2) | `test_gate.AfterReview` | 08 → 09 |
> | workplace 4-state classification | `test_workplace.*`, survey 216 → 1 disagreement | 05 → 07 |
> | old yes does not carry over to the new proposal | real run `runs/04` | — |
>
> What Arundhati checked herself: approved 7e13f1dd and deferred 42d3d934 at her own terminal (`approvals.jsonl`);
> opened 8421434 and 8039548 in Safari by hand (CONTROLLED-FAILURE field 5); ran `repro_findings.py` before and after
> the fix (`evidence/review/02`, `04`); reviewed the workplace survey (`evidence/workplace/REVIEW-…`).
> Gates G1–G7 are cleared by code at `act` time. The only human gate is the `decide` step, and only arundhati-k can pass it.

**Checked:** which properties, by which of my own tests (name them) [ARUNDHATI]

**How:** by hand / by a test I wrote before reading Claude's code / by recomputation / with Claude's help (say which parts) [ARUNDHATI]

**Cleared by:** who cleared which gate [ARUNDHATI]

**Not checked:** at least three real items [ARUNDHATI]

**Not claiming:** what this agent does not show [ARUNDHATI]

**Signed or withheld:** ____________ (name, date) [ARUNDHATI]
