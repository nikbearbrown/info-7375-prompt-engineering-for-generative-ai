# 05 · Gates

Packet: [01 brief](01-brief.md) · [02 data-boundary](02-data-boundary.md) · [03 action-surface map](03-action-surface-map.md) · [04 plan](04-plan.md) · **05 gates** · [06 premortem](06-premortem.md) · [07 evidence](07-evidence.md) · [08 artifact](08-artifact.md) · [09 audit-note](09-audit-note.md) · [10 transfer-reflection](10-transfer-reflection.md)

Every consequential step in this agent's history has a gate that binds a yes to exact content:

| Gate | Binds to | Who decides | Expiry or scope | Where |
|---|---|---|---|---|
| JS2 state reset | one board, one run | me, `--approve-state-reset <board>` on the command line | that run only; not remembered | [../../js2-loop-tools-diff/GATE.md](../../js2-loop-tools-diff/GATE.md), section 5 |
| JS4 plan | PLAN v5, approved before any JS4 code | me | that plan; changes logged, not edited in | [../../js4-plan-evidence-memory/PLAN.md](../../js4-plan-evidence-memory/PLAN.md), section 10 |
| Each live fetch (JS5) | the three allow-listed boards, one fetch | me, "go" in chat | one fetch each (three on 2026-12-13) | [04-plan.md](04-plan.md), steps 4, 11, 14 |
| **JS5 shortlist gate** | the **fingerprint** of the exact proposal (scope, items, times) | **only me**, at a terminal | **24 hours**; at most 10 items per review | [../APPROVAL.md](../APPROVAL.md) |

## The JS5 gate in one line per condition

An approval counts only if: A1 typed by me at a terminal · A2 its fingerprint equals the proposal's now · A3 before expiry ·
A4 scope unchanged (live, allow-listed, persona hash) · A5 every item decided, at most 10 · A6 no flagged item approved ·
A7 a live re-check **after** my decision finds every approved posting unchanged · A8 not paused · A9 not used, not revoked.

## No, not yet, and someone else

- **Refuse** (no), **defer** (not yet), **escalate** (needs someone else, named) per item.
- Refuse-all or defer-all for the whole proposal.
- In the real run, 7 of 10 were escalated to "the candidate (work authorization unknown)". He is fictional, so they stay open
  ([../REGISTER.md](../REGISTER.md), section 5).

## While review is pending

Nothing is approved by default. Items 11–44 wait in `queue.json` as *waiting, not approved*. An undecided proposal expires
after 24 hours and needs a new fetch.

## Effects and rollback limits

`apply` writes one local file, once. I can revoke an approval (`gate revoke`), which stops it counting. But a list already
read cannot be un-read, and a fetch already made cannot be taken back.

## Tested by

- the controlled failure: A7 caught a closed posting ([../controlled-failure/README.md](../controlled-failure/README.md));
- the one-posting change (A2), the replay (A9), and Claude Code's shell (A1) ([../gate-evidence/](../gate-evidence/));
- 14 offline tests ([../tests/test_gate.py](../tests/test_gate.py)).

The premortem predicted what could get past these gates ([06-premortem.md](06-premortem.md)).
