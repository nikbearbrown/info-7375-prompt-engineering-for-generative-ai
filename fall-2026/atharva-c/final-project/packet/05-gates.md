# 05 · Gates

*Drafted by Claude from `sf/approve.py`, `sf/gate.py`, `sf/export.py`.*

## Gate 1: approve a suite for export (the human gate)

**Who:** a name in [owners.json](../owners.json) (`atharva`).

**What the approver sees** (`python -m sf.approve out/<run> --approver atharva`):

1. The proposer, the loop's exit and reason, and which dev faults were and were **not** caught.
2. For each test: its id, type, `error_if`, the rationale, **the exact SQL** that will run, and its failing-row counts on clean dev data and on each dev fault. The approver answers "reviewed? [y/N]" for each test.
3. The fingerprint: SHA-256 over every field of the proposal (v2). v1 left the summary lines out, which was review finding 5. The approver must type its first 12 characters. A mismatch records nothing.
4. The choice: `approve`, `reject` or `defer`, plus an optional note.

**How the yes is bound to what was seen.**

- The approval row stores the fingerprint and the ids marked reviewed.
- At export, E2 recomputes the fingerprint from `proposal.json`, so an edit after approval is refused (FC07).
- E3 re-runs the suite and compares counts, so a data change after approval is refused (FC08).
- E4 requires every test to have been marked reviewed.
- E5 expires the approval after 7 days.
- E7 refuses duplicate test ids, which would make export silently drop an approved test (review finding 2).
- `sf.evaluate` labels a result "APPROVED and exported" only if the dbt files match the approved suite byte for byte (review finding 8).
- A later `reject` or `defer` for the same fingerprint revokes the yes, because the latest row wins.

**What the approver does *not* see at this gate.** Held-out results. The evaluation runs after export. A person who wants them first can run `sf.evaluate` before approving, but then the held-out slice is spent for that suite ([CONTROLLED_FAILURE.md §4](../CONTROLLED_FAILURE.md#4-recovery-atharvas-decision)).

**Refusal, deferral.** `reject` and `defer` are recorded and never allow export. Export prints every failed check by code.

**Status:** two human decisions are recorded in `approvals/approvals.jsonl`: Atharva rejected the v2 suite `91c1a3372056` (`7e1fba3`) and approved the recovery suite `c9f2b0532e8a` (`3d5dc91`). Fixture approvals exist only inside scratch copies (FC06–FC08, the dbt cross-check).

**No route through MCP.** The MCP server (added 2026-12-17) has no approve or export tool; `propose_suite` returns the `sf.approve` command for a person to run ([03](03-action-surface-map.md)).

## Gate 2: the recovery decision

After an evaluation shows noise or misses, a person chooses what to drop, widen or keep, and records it with `sf.revise --by <name> --why "<reason>"`. The revised suite goes back through Gate 1. The decision is not automated, because it trades alert noise against catching faults on columns the dev catalogue never touched. That is a judgment about the team that will receive the alerts ([DRIVERS_SEAT.md](../DRIVERS_SEAT.md)).

## Gate 3: changing the rules

`budget.json`, `owners.json`, `faults/catalogue.json` and `data/` are writable by no code path (`PROTECTED` in `sf/policy.py`). Changing them takes a dated, committed edit by Atharva.
