# 09 · Audit note

I have not run an independent review for this packet. My pre-review forecast is that a reviewer will flag the low SEEDED hit rate, ask how the old C2 card can be approved, and notice the path in the dev ledger. I will record the reviewer's dated findings, my judgment of each and any change with evidence.

I would ask the reviewer to start with the four LIVE SEEDED misses. C1, C3 and C4 never split; C5 flipped on regrade. The C4 variant increased agreement from 3/4 to 4/4, counter to the plant's aim. [Live dev ledger](../out/dev-live-1/ledger.jsonl) · [Planted results](../out/planted-dev/result.json).

## Gap Account

- A green suite can miss an intent mismatch. The older gate could write reading A even after a B answer. I required a provenance check after reviewing that behavior. [Gate tests](../tests/unit/test_step8.py).
- The CLI verifies the bytes and digest, but it cannot tell whether I read the card. A script that extracts a digest and submits approval can skip the meaningful human review. I use that shortcut only in the fixture quick start.
- A grounded citation only proves presence. The FIXTURE card cites a greeting and cannot substantiate either reading. On Dec 20, 2026, at 10:26 EST, I compared the scripted retry with the ES2007a transcript. “Could you s take it off?.” occurs at 00:00:44, but the opening remark does not support C2. I rejected the recovered pass and left the pair incomplete for review. The fixture ledger still records the automatic pass. The P1 distinction matters: the deterministic check rejected fabrication, but only the relevance review rejected the scripted retry. [Sign-off](../SIGN-OFF.md) · [Injected sequence map](../evidence/controlled-failure/seqs.json).
- I can verify internal ledger consistency. A chain alone cannot prove provider liveness or detect truncation against an unknown endpoint. I can compare against the separately saved event counts and whole-file digests in the [manifest](../evidence/manifest.json).
- I cannot infer usefulness to a PM from a code review. The small sample, one regrade, two judges from the same family and reuse of cached events limit what the result can establish. The lock prevents an accidental second run within the same output state but is removable. The system also cannot find requirements the rubric omits, such as the 250-word PRD limit. [PRD](../data/ami/constructed/recap-prd.md) · [Held-out code](../readback/heldout.py).

[← Previous: Artifact](08-artifact.md) | [Next: Transfer reflection →](10-transfer-reflection.md)
