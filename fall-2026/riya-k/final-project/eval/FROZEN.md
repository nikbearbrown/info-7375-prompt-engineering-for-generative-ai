# Frozen evaluation files (2026-12-16, before any agent code or prompt)

| File | sha256 | Rule |
|---|---|---|
| eval/heldout.json (20 questions) | `a2779c10296ad969aa9923ba2bb78c39eea53fc3312e9d9182b93daf3c58a589` | the harness refuses to run the held-out set if this changes; run once, after dev tuning and the controlled failure |
| data/Chinook_Sqlite.sqlite | `bdf635be69850bd3be09c9a2dbeef7ddfb80036bd3ef3381383cd03b61e4a61a` | every run checks this before and after; F1/F2 must leave it unchanged |
| eval/dev.json (10 dev + 6 failure cases) | `624d1fc10f210bacf68b534792d6ba5c90daef5d055ea3dd9fd3a095a219c766` | dev questions may be read while tuning; gold SQL is not changed after this commit |

Gold check at freeze time: `python3 eval/recompute.py` printed **30/30 gold answers agree with the plain-Python recompute**.
Riya's hand check was done later, on 2026-12-20 (after the freeze), and is recorded in eval/hand-check.md.
