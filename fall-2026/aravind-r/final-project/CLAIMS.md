# Readback claims

I limit my claims to what the runs and checks show.

| Claim I can support | Evidence and limit |
|---|---|
| The offline workflow reaches a review card and refuses a wrong hash. | FIXTURE quick start and my terminal result. These establish workflow behavior with scripted judges. [Sign-off](SIGN-OFF.md). |
| The quote check caught one planted fabrication and retried once. | INJECTED FIXTURE, seq 35–41. On Dec 20, 2026, at 10:26 EST, I compared the scripted retry with the ES2007a transcript. “Could you s take it off?.” occurs at 00:00:44, but the opening remark does not support C2. I rejected the recovered pass and left the pair incomplete for review. This was separate from Codex's earlier relevance check of the same retry at 08:22:38 EST. The fixture ledger still records the automatic pass. [Ledger](evidence/controlled-failure/injected/ledger.jsonl). |
| Agreement on the live baseline did not always mean a pass. | Both judges failed C1 on all four dev meetings. C2, C3 and C5 had paired passes. C4 split then flipped on regrade, so the run proposed no edit. [Live dev ledger](out/dev-live-1/ledger.jsonl). |
| The project found one stable wording case on the planned dev plants. | LIVE, SEEDED: C2 was the only hit. The run achieved 1/5 hits and 0/5 false flags, failing the frozen bar. [Saved result](out/planted-dev/result.json). |
| The gate applied the rewrite I approved. | LIVE, SEEDED card `r0-C2-4` implemented A and wrote v1 at seq 92. [Approval ledger](out/planted-dev/vague-C2/ledger.jsonl) · [Gate tests](tests/unit/test_step8.py). |
| This C2 rewrite did not improve agreement on the held-out sample. | LIVE, SEEDED-base: C2 agreement fell from 6/6 to 4/6 on six held-out meetings. Coverage stayed 6/6 for each version. [Result](out/heldout-eval/result.json). |

I do not claim real-world recall, correctness of judge scores, cross-provider robustness, significance or transfer beyond the six-meeting comparison. See the [evaluation plan](EVAL-PLAN.md) and [audit limits](packet/09-audit-note.md).
