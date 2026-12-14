# 08 · Artifact

Packet: [01 brief](01-brief.md) · [02 data-boundary](02-data-boundary.md) · [03 action-surface map](03-action-surface-map.md) · [04 plan](04-plan.md) · [05 gates](05-gates.md) · [06 premortem](06-premortem.md) · [07 evidence](07-evidence.md) · **08 artifact** · [09 audit-note](09-audit-note.md) · [10 transfer-reflection](10-transfer-reflection.md)

## The usable output

[../approved/apply-later-2026-12-14T004551Z.json](../approved/apply-later-2026-12-14T004551Z.json): the postings I approved for
the fictional candidate to read, and apply to himself if he chooses. Written once, at 20:22:01 Eastern on 2026-12-13, after a
re-check against live fetch 3.

| Posting | Location | Link |
|---|---|---|
| Backend Software Engineer – Application Development (Palantir) | New York, NY | https://jobs.lever.co/palantir/ab7e3425-81d5-4705-a7b5-cd60c8a45cdb |
| Backend Software Engineer – Infrastructure (Palantir) | New York, NY | https://jobs.lever.co/palantir/6fe5515f-f677-4d98-8ac2-1775a425f5e7 |
| Backend Software Engineer – Infrastructure, Foundations (Palantir) | New York, NY | https://jobs.lever.co/palantir/fb2d3222-dbd8-4e03-8d39-47b820e9509c |

Escalated, open, needs the candidate: 7 postings (`../runs/2026-12-14T004551Z/decision-f7fa1cc0f5c7.json`).
Waiting, not reviewed: 34 (`queue.json`).

**What it is not:** a list of good jobs for Aarav. It is three postings that passed five word rules, carried no clearance
requirement the flag recognizes, were judged by me in about a minute each, and were still on the board at 20:21:58. The
SEEDED recovery list (`../controlled-failure/recovery/apply-later-SEEDED.json`) is **not** a real list.

## Reproduction route (offline, from a fresh clone)

```bash
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/varnika-m/js5-gate-register-run
python3 -m unittest tests.test_gate -v          # 14 tests, constructed data, no network
python3 -m js5.claims_check                      # recomputes all 15 claims from the saved records
python3 -m js5.recheck 2026-12-14T004551Z 2026-12-14T012158Z   # the independent re-check, from saved bodies
python3 -m js5.gate status 2026-12-14T004551Z    # fingerprint now vs stored; the bound decision
```

These read the saved bodies, so they reproduce the record, not today's boards. A new live run needs a new proposal, a new
decision by a person at a terminal, and a new re-check (README, "Live commands").
