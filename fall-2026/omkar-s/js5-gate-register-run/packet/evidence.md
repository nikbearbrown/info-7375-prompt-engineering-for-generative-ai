# 7. Evidence

*Packet document 7 of 10. Previous: [pre-mortem](pre-mortem.md "says: a stale list put forward as today's"). Next: [artifact](artifact.md "says: Artifact"). Written by Claude Code, 2026-12-12.*

Every claim in the final report is traced to a record, and recomputed from it, in [CLAIMS.md](../CLAIMS.md "says: Orphan claims removed"). The order things happened in is [evidence/TIMELINE.md](../evidence/TIMELINE.md "says: the order things happened in").

## How each kind of evidence was produced

| kind (Chapter 15) | what | where |
|---|---|---|
| **live observation** (LIVE) | day-5 boards; the per-posting rechecks; the demo's one fetch | `runs/2026-12-12T09-57-52Z-day5-live/`, `gate-log/*-live.json`, `evidence/outputs/demo-fetch/` |
| **saved observation** (SEEDED) | JS4 day 1's board bytes from 2026-11-17, used for the stale list | `../js4-plan-evidence-memory/runs/2026-11-28T16-56-52Z-day1-seeded/` |
| **deterministic fixture output** (CONSTRUCTED) | the gate, register and packet tests; the demo's approver, decisions and employer edit; 7 evaluation items | `tests/`, `evidence/outputs/gate-demo.txt`, `evalset/postings.jsonl` |
| **model output** | Claude's 5 posting summaries and the run narrative on day 5 (`claude-sonnet-5-5`, $0.132 in total) | `runs/2026-12-12T09-57-52Z-day5-live/*/claude/` |
| **code inspection** | "no code to send or log in" | `python3 -m js5.claims check`, K12 |
| **human observation** | **[Omkar]**: the recovery review, the review judgments, the sign-off | CONTROLLED-FAILURE Part D, audit-note, README |

## Commands, and what they printed (Claude Code's runs, 2026-12-12 UTC)

| command | result | output |
|---|---|---|
| `python3 -m js4.run --mode live --label day5-live` | INCOMPLETE (exit 3). 905 postings, 5 kept, 3 boards suspect (Spotify 0 after 110; Greenhouse Webflow 0 with no earlier look; HubSpot 51 vs 141) — corrected 2026-12-13 from "2 boards suspect" (review R-5; `counts.json` `boards_suspect: 3`), memory v8 → v10 | [REPORT](../runs/2026-12-12T09-57-52Z-day5-live/REPORT.md "says: Status: INCOMPLETE") |
| `python3 -m js5.gate check <stale> --live` | REFUSED, 3 × 404 | [cf-2](../evidence/outputs/cf-2-check-planted.txt "says: REFUSED  proposal 997d5430aa705849") |
| `python3 -m js5.gate check <fresh> --live` | DEFERRED, no decision; 5/5 live | [cf-5](../evidence/outputs/cf-5-rebuild-after-code-change.txt "says: DEFERRED  proposal 4aae4cb3bfe7fccc") |
| `decide` (Omkar, at his terminal), then `release` (2026-12-13) | APPROVED; 5/5 rechecked live; list released | [release log](../gate-log/4aae4cb3bfe7fccc-2026-12-13T07-45-17Z-release-live.json "says: APPROVED"), [released list](../approved/2026-12-12-4aae4cb3bfe7fccc.md "says: Approved by Omkar Salian") |
| `python3 tests/omkar_scenarios.py` (Omkar, after his frozen predictions) | 9 of 10 matched; S6 differed. After the v2 fix (APPROVAL §8), Claude Code's rerun gives 10 of 10 (`evidence/outputs/scenarios-rerun-after-v2-claude-2026-12-14T02-20-57Z.txt`) | [output](../evidence/outputs/omkar-scenarios-2026-12-13T20-31-48Z.txt "says: 9 of 10 predictions matched") |
| `python3 -m js5.review` (Omkar, after his 3 predictions) | 8 findings, judged in the audit note | [review](../review/REVIEW-2026-12-13T22-08-34Z.md "says: Review of the packet") |
| `python3 -m js5.evalset run` (twice) | 64.3% skip, then 67.9%; 4 still fooled | [run 1](../evidence/outputs/evalset-run-1.txt "says: skip rate 64.3% of 28"), [run 2](../evidence/outputs/evalset-run-2.txt "says: skip rate 67.9% of 28") |
| `python3 -m js5.demo` | every verdict on a copy of day 5 | [gate-demo](../evidence/outputs/gate-demo.txt "says: Refuse, defer, escalate on P1") |
| tests, `js5.claims check`, `js5.packet check`, `js5.register check` | see README "What ran" | `evidence/test-runs/` |

## Independence, stated per check

The recheck (A7) is independent of the builder's clock, but not of the employer's database. That is the same limit JS4 wrote down for C1 ([JS4 EVIDENCE §3](../../js4-plan-evidence-memory/EVIDENCE.md#3-independence-honestly "says: Different request and time, same ATS database")), and the one Omkar did not accept as enough to call a job live ([JS4 README, driver's seat](../../js4-plan-evidence-memory/README.md#drivers-seat "says: I don't think checking the same ATS is really enough")).

A3's re-derivation runs the same builder code, so it is **not** independent of a builder bug. The controlled failure showed exactly that ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md#part-c-the-independent-observation-and-the-gap "says: A check run by the same code is not independent")).
