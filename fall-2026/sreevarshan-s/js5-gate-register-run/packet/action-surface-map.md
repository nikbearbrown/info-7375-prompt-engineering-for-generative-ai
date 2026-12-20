# Action surface map

*Claude's draft, 2026-12-07; PENDING the author's review. Every action the system can take, who may trigger it, the guard, and the test that holds the guard. The forbidden list mirrors [../REGISTER.md](../REGISTER.md#3-forbidden-actions).*

## Allowed actions

| Action | Who triggers | Module | Writes | Guard | Test |
|---|---|---|---|---|---|
| Rebuild or verify the input bundle | anyone, offline | `js5.bundle_inputs` | `inputs/` (build only) | refuses unknown files and privacy hits | `tests/test_bundle_*.py` |
| Evaluate postings and build a proposal | anyone, offline | `js5.gate` via `js5.offline_run` | `output/runs/<stamp>/` | proposal only from fresh evidence, ≤ 10 postings, one allowed action | `tests/test_gate.py` |
| Record a decision on a proposal | **the author only**, in a terminal | `js5.approve` | `approvals/<fingerprint>.json` | TTY required; typed name, fingerprint prefix and each flag; no overwrite; clock not settable | `tests/test_approve_cli.py` |
| Act on a decision | anyone, but it acts only on a valid TEST record in TEST folders. Under NARROW no production record authorizes anything (rule 16) | `js5.supervised_run` | `output/approved_shortlist.json` (append), `output/audit.jsonl` (append) | rules 0–16 ([gates](gates.md#approval-rules-0-16)); PAUSE file defers | `tests/test_supervised_run.py`, `tests/test_approval.py` |
| Refresh liveness | **the author's explicit yes** | `js5.refresh_liveness --live` | `output/refresh/<stamp>/` | host allow-list, limits, dry run by default | `tests/test_refresh_liveness.py` |
| Demonstrate with TEST records | anyone, offline | `js5.demo`, `js5.controlled_failure` | `output/demo/`, `output/controlled_failure/` | test mode only; never `approvals/` or production outputs | `tests/test_offline_run_and_demo.py`, `tests/test_controlled_failure.py` |
| Pause the supervised run | the author | create a file named `PAUSE` | — | the supervised run defers (reason `paused`) and appends one audit line. Other modules (gate, offline run's gate step, demos, evaluation, refresh) do not check PAUSE | `tests/test_supervised_run.py` |

The one action written into any proposal is `shortlist_for_manual_review` (`js5/canonical.py` `ALLOWED_ACTIONS`). Rule 15 refuses any other.

## Forbidden actions (no code path exists)

| Forbidden | Why it cannot happen |
|---|---|
| Apply to a job, open an apply URL | `applyUrl` is never read; there is no browser or form code |
| Send an email, message or DM | no mail, chat or HTTP-client import outside the refresh module |
| Log in or create an account | no credentials are read or stored; privacy tests scan tracked files |
| Act on a fabricated or unverifiable approval | **Fail closed (R1, C22).** A production record never authorizes anything: rule 16 refuses every one, including a hand-written file with the right strings and a record made by `js5.approve`. Shown in `output/demo/fabricated_production_record_refused/`. This is a refusal, **not** human authentication ([audit-note.md](audit-note.md#status-after-the-narrow-decision-2026-12-08)) |
| Scrape or make any other live request | only the refresh module may use the network, and only on two hosts |
| Push, or submit to Canvas | not code; held as [human gate](gates.md#human-gates) G5 |

## Who is who

- **The author** is the only approver (decision Q5, [../APPROVAL.md](../APPROVAL.md#13-decisions-supplied-by-the-author-2026-12-07)).
- **Claude** may recommend, but cannot record or simulate the author's approval.
- **TEST fixtures** carry reviewer `TEST-FIXTURE-NOT-A-HUMAN` and are refused outside test mode.

[premortem.md](premortem.md) lists what happens if a guard fails.
