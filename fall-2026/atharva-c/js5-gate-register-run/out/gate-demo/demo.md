# Gate demo — one posting changes (SEEDED)

Simulated clock (2026-11-30T06:00:00Z), simulated approval, simulated recheck. One planted edit. Source: the real Nov 30 run. Produced by `python3 -m agent.gate_demo`.

Batch 1 fingerprint: `cd0fe110a1ae118b13196c4246155b0b80b871eadb33722086109f4581cafcc9` (8 items).

## 1. Unchanged run, batch 1 approval

**APPROVED** — recomputed fingerprint `cd0fe110a1ae118b…`

- (no reasons: every predicate held)

## 2. Same approval after one planted edit: SEEDED DEMO: affirm:8016866003 pay text '$165,000 - $225,000' -> '$125,000 - $150,000' (1 occurrence(s))

**REFUSED** — recomputed fingerprint `f57ce56d1ea9e186…`; changed items: ['affirm:8016866003']

- P2 REFUSED: recomputed f57ce56d1ea9 != proposal cd0fe110a1ae; items changed since the proposal was built: ['affirm:8016866003']
- P2 REFUSED: affirm:8016866003: the proposal's stored item differs from the raw files (pay, text_sha256)
- P9 REFUSED: affirm:8016866003: live but changed since the proposal (text)
- P2 REFUSED: approval is for cd0fe110a1ae; this batch is cd0fe110a1ae (recomputed f57ce56d1ea9)

## 3. Batch 1's approval presented for batch 2

**REFUSED** — recomputed fingerprint `1d92847ae0f34e32…`

- P2 REFUSED: approval is for cd0fe110a1ae; this batch is 1d92847ae0f3 (recomputed 1d92847ae0f3)
- P5 REFUSED: approver did not mark as reviewed: ['affirm:7749755003', 'affirm:8017340003', 'affirm:8040751003', 'affirm:8181183003', 'affirm:8201469003', 'wealthfront:eccc8bc6-81e4-4d43-af11-b246ba28c56e']
