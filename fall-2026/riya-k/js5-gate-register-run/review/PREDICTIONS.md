# Predictions before the Claude review (locked: committed before the review ran)

Riya Kapadnis · 2026-12-13 · picked by me from a list Claude drafted from the packet; I chose 3 of 4.

| # | Predicted finding | Where | I expect it to be |
|---|---|---|---|
| P1 | **Eval labels are unreliable.** My labels contradict the case design (S6 shows HTTP 404 and I said keep; S4 title says "Senior" and I said keep), so "11/21" mixes agent errors with my labeling errors. | `FINDINGS.md` F4, F5; `evalset/RESULTS.md` | genuine |
| P2 | **The recovery is not fully real.** The change was SEEDED, and the real list was written with my original yes, so the recovery path never wrote a real corrected list. | `packet/06-premortem.md`; `runs/20261213T215356Z-live/controlled-failure/` | genuine, but by design |
| P3 | **The human gate was a rubber stamp.** 3 min 14 s for 10 postings (about 19 s each) means "approved" is not evidence of a careful read. | `FINDINGS.md` F8; `APPROVAL.md` §6 | genuine |

Not picked (so it does not count as a prediction): privacy of third-party names in committed raw bodies (REGISTER §1).
