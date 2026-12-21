# 04 — Plan

*Drafted by Claude Code on 2026-12-20. Each step names what it needs, the evidence on its outgoing edge (what must be true
before the next step may start), and its stop or refusal path. Commits are this folder's, times Eastern.*

```mermaid
flowchart TD
  S0[S0 copy JS5 + JS2 tests] --> S1[S1 contract, eval plan, deliberate cases, prediction]
  S1 --> S2[S2 tests, red]
  S2 --> S3[S3 final/ code, green]
  S3 --> S4[S4 controlled failure, SEEDED]
  S3 --> S5[S5 live fetch]
  S5 --> S6[S6 proposal]
  S6 --> S7[S7 held-out draw, committed]
  S7 --> S8[S8 Claude judge labels]
  S8 --> S9[S9 evaluation]
  S9 --> S10[S10 claims check]
  S10 --> S11[S11 review: predictions first, then read-only critique]
  S6 --> G4{G4 Varnika decides at her terminal}
  G4 -->|approve| S13[S13 re-check fetch after the decision]
  S13 --> S14[S14 Varnika applies at her terminal]
  S14 --> S15[S15 trail audit]
  G4 -->|refuse / defer / escalate / no decision| W[nothing written; queue waits]
```

| Step | Needs | Evidence on the outgoing edge | Stop or refusal path |
|---|---|---|---|
| S0 copy | JS5 at its final commit | `COPIED.json`: 99 hashes equal the sources; 138 tests OK (`fdd4817e`, 14:49) | a mismatch stops the copy |
| S1 contract | S0 | [CONTRACT.md](../CONTRACT.md), [eval/PLAN.md](../eval/PLAN.md), [deliberate.json](../eval/deliberate.json), [PREDICTION.md](../controlled-failure/PREDICTION.md) committed with no `final/` folder (`0a8bdcdd`, 14:56) | — |
| S2 tests | S1 | 17 tests fail with no `final/` (`cb5c26d6`, 14:57) | — |
| S3 code | S2 | the same tests pass; 155 total (`271c2f7a`, 15:01) | tuning on development data only (PLAN section 1) |
| S4 controlled failure | S3 | steps 1, 2, 3a and 4 as predicted; step 3b was added unpredicted (`0fed5713`, 15:04). After the review the trail is stricter: step 2 now fails T3 and T6 | it runs only in temporary sandboxes; the real `approved/` is never a target |
| S5 live fetch | S3 committed (so the fetch postdates v4; most of its postings do not: review finding 1) | `check_run.py`: SUPPORTED ([../evidence/](../evidence/check-run-2026-12-20T200432Z.txt)) | the loop's exits and budgets ([../GATE.md](../GATE.md) sections 1–2): 5 boards, 8 requests, 120 s; a raised budget is refused |
| S6 proposal | S5 | fingerprint recomputes (claims C4) | refused if a proposal already exists for the run |
| S7 held-out draw | S6 | `items.json` committed before any label (`a6e3bb2d`, 15:04; amendments `b248a12a`, `0461697b`) | `select` refuses to redraw |
| S8 labels | S7 | 17 replies, all accepted by the validator | a reply is never re-asked or repaired |
| S9 evaluation | S8 | [../eval/RESULTS.md](../eval/RESULTS.md) (`d32a2ca3`, 15:09) | a failed line is reported, not retuned on the held-out set (PLAN section 3) |
| S10 claims | S9 | `python3 -m final.claims`: every claim recomputed | exit 1 on any mismatch |
| S11 review | S10, a frozen commit | [09-audit-note.md](09-audit-note.md) | the reviewer may read, not edit (`--tools "Read,Grep,Glob"`) |
| **G4 decision** | S6, before `expires_at` 2026-12-21T20:04:44Z | a decision file whose hash is logged | **pending**: Varnika has not decided. Until she does, nothing is written ([05-gates.md](05-gates.md)) |
| S13 re-check | G4 | a live fetch that started after the decision | A7 refuses an older one |
| S14 apply | S13 | the list, or nothing | A1a, A1b, A2–A9 |
| S15 trail | S14 | T1–T6 | exit 1 on any failure |

**Replanning triggers:** a pass line fails (report, do not retune on the set that found it); a finding reopens a
decision (log it in [../FINDINGS.md](../FINDINGS.md), as F1 and F3 did); the proposal expires before Varnika decides
(a new fetch and a new proposal, not a re-dated one).
