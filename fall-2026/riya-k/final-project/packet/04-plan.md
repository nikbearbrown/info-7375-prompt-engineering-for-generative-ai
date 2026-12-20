# 04 · Plan

Steps in the order they were done, with what each depended on, the evidence on each edge, and the stop / refusal paths.

```mermaid
flowchart TD
  C[CONTRACT.md<br/>59d2b67] --> E[eval frozen: 10 dev, 20 held-out sha256, 6 failure cases<br/>fbbc082]
  E --> T[tests before code, failing<br/>b30970b]
  T --> I[implementation: 35/35 tests, 6/6 wrong versions caught<br/>81974ce]
  I --> P[no-tools probe passed + control failed<br/>bc6c7c4]
  P --> D[live dev runs x3: 30/30]
  D --> F[SEEDED controlled failure: caught 4.62x<br/>cdeab5e]
  F --> H[Riya hand check 8/8<br/>580752e]
  H --> R[Riya's recovery: v1.1<br/>5dd9842]
  R --> HO[held-out once: 1 and 3 attempts<br/>4907cde]
  HO --> G{Riya's gate on the report card}
  G -->|approve| PUB[published/.../REPORT.md]
  G -->|refuse / defer| NO[nothing published]
```

| Step | Depends on | Evidence on the edge | Stop / refusal path |
|---|---|---|---|
| Contract | my decisions (2026-12-15/16) | `CONTRACT.md` committed before any code (git order) | — |
| Freeze eval | contract | `eval/FROZEN.md` sha256s; `python3 eval/recompute.py` → 30/30 (caught my Q02 tie mistake, FINDINGS F1) | the harness refuses the held-out file if its sha256 changes (test T10) |
| Tests first | contract | commit `b30970b` fails with ModuleNotFoundError | — |
| Build | tests | `python3 -m unittest discover -s tests` | — |
| Probe | build | evidence/probe-no-tools.json | `cli run` exits if the probe fails |
| Per question (the loop) | probe | runs/*/log.jsonl: observe / decide / act / check / stop events | stops: answered · abstained · refused (write) · could_not_answer (3 failed checks) · budget_exhausted (150 calls). "done" stops nothing (test T4–6) |
| Controlled failure + recovery | dev only | controlled-failure/ | — |
| Held-out once | recovery done, nothing tuned after | runs/20261220-heldout-live-*/ | one infrastructure re-run allowed (not needed) |
| Gate | held-out card | [05-gates.md](05-gates.md) | refuse / defer / expired / changed card → nothing published |

Back: [03-action-surface-map.md](03-action-surface-map.md) · Next: [05-gates.md](05-gates.md)
