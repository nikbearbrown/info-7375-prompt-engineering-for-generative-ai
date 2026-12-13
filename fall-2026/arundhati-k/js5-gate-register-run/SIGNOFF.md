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

## Sign-off — Job-Search Agent 5

**Checked:**
I personally checked the following:

1. Approval and deferral decisions: approved `7e13f1dd` and deferred `42d3d934` at my own terminal.
2. Live posting verification: manually opened postings `8421434` and `8039548` in Safari to check the controlled-failure behavior (field 5).
3. Review findings: ran `repro_findings.py` before and after the fix to check whether the reported issues could be reproduced.
4. Workplace classification: reviewed the workplace survey and its remaining disagreement.
5. Approval behavior: reviewed the recorded approval decisions in `approvals/approvals.jsonl`.

**How:**
I performed the terminal approval and deferral checks, opened the job postings manually in Safari, and ran the reproduction script before and after the fix.
Claude wrote the automated tests in `tests/` before the corresponding implementation. The tests initially failed and subsequently passed. All 64 tests passed in log `09`. I used Claude's assistance for test creation, implementation, and evidence organization. I reviewed the results and performed the manual checks described above. I did not write the automated tests myself.

**Cleared by:**

* G1–G7: cleared by the code at `act` time.
* Human approval: handled through the `decide` step. Only `arundhati-k` can provide this approval.
* I personally performed the terminal approval and deferral checks recorded in `approvals/approvals.jsonl`.

**Not checked:**

1. I did not independently write or recreate all 64 automated tests.
2. I did not independently verify every possible job-posting classification against its original source.
3. I did not verify that every live job posting remains available after the recorded checks.
4. I did not establish that the agent will make correct decisions for every possible real-world job posting.
5. I did not independently verify every implementation detail written by Claude.

**Not claiming:**

* That I wrote the automated tests.
* That passing all 64 tests proves the agent is completely error-free.
* That every job classification is guaranteed to be correct.
* That all job postings remain live and accessible.
* That the agent makes final human approval decisions independently.
* That all possible failure scenarios have been tested.

**Signed or withheld:**
Arundhati Kandelkar
December 13, 2026
