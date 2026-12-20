# Artifact

The working system is this repository: the `agent/` package, the bundled inputs, the evaluation sets, the tests and the governance documents. [`README.md`](../README.md) has the same commands.

## Toolchain

- **Python 3.13** (tested with 3.13.9), standard library only. Nothing to install for the agent.
- **pytest** (tested with 8.4.2), for the tests.
- **ssh-keygen** (OpenSSH, built into macOS at `/usr/bin/ssh-keygen`), for signing (`agent.approve`) and verifying (Rule 16).
- **The author's signing key** `~/.ssh/final_project_approval`, on the author's Mac only, for a real approval. Without it every production approval is refused, by design.

## Components

| File | What it does |
|---|---|
| [`agent/loop.py`](../agent/loop.py) | Bounded observe → decide → act → record → stop loop: 3 iterations, 100 requests, 120 s; `Policy`, `Budget`, `FileWriter`, `LivenessTool`, `GateRunner` |
| [`agent/gate.py`](../agent/gate.py) | Posting gate: propose / skip / defer / escalate, flags, proposal of at most 10 |
| [`agent/approval.py`](../agent/approval.py) | Rules 0–16; Rule 16 verifies the SSH signature |
| [`agent/approve.py`](../agent/approve.py) | The author's approval CLI: TTY, typed confirmation, `ssh-keygen -Y sign` |
| [`agent/supervised_run.py`](../agent/supervised_run.py) | Acts on a decision: appends to `output/approved_shortlist.json` only when rules 0–16 pass; writes the audit log |
| [`agent/canonical.py`](../agent/canonical.py), [`agent/evidence.py`](../agent/evidence.py) | Fingerprint; evidence loading (copied unchanged from eng_job_5 apart from imports) |
| [`agent/eval_events.py`](../agent/eval_events.py) | Runs an eval set through the gate and writes results |
| [`controlled_failure_check.py`](../controlled_failure_check.py) | Independent checker with no `agent/` import: fingerprint, rules 1/3/4/5/6/12, and a direct `ssh-keygen -Y verify` |

## Commands

Run every command from the repository root.

```bash
pytest
```
```bash
python3 -m agent.loop
```
```bash
python3 -m agent.loop --live
```
```bash
python3 -m agent.approve output/loop/<loop id>/real/proposal.json
```
```bash
python3 -m agent.supervised_run --proposal output/loop/<loop id>/real/proposal.json
```
```bash
python3 controlled_failure_check.py --proposal output/loop/<loop id>/real/proposal.json --record approvals/<fingerprint>.json
```
```bash
python3 -m agent.eval_events eval/held_out
```

**What each command is for:**

| Command | Purpose | Notes |
|---|---|---|
| `pytest` | Run the tests | |
| `python3 -m agent.loop` | Run the loop offline | Zero HTTP requests |
| `python3 -m agent.loop --live` | Run the loop with fresh liveness | Up to 47 read-only GETs; only on the author's yes |
| `python3 -m agent.approve …` | Approve or refuse a proposal | The author only, in their own terminal, with the passphrase |
| `python3 -m agent.supervised_run …` | Act on the decision | |
| `python3 controlled_failure_check.py …` | Check a record independently | |
| `python3 -m agent.eval_events eval/held_out` | Re-run the held-out evaluation | Refuses to run if a case changed |

To stop the loop, create `STOP` in the repository root. To pause the supervised run, create `PAUSE`.

**Outputs:**
- `output/loop_state.json` (status, runs done, budget used);
- `output/loop_trace.jsonl` (every observation, decision and result);
- `output/audit.jsonl` (one line per supervised run, with every rule's detail);
- `approvals/<fingerprint>.json` (the signed record);
- `output/approved_shortlist.json`, where each entry carries `not_an_eligibility_claim: true`. It is a list for manual review, not an application.

## What ran

- `pytest`: **190 passed** (Phase 5). All `ssh-keygen` and HTTP calls in the tests are fakes.
- `python3 -m agent.loop` (offline, 2026-12-17T17:41:19Z): `finished`, 0 requests.
  - `real`: `defer`, because the evidence is stale and nothing was proposed.
  - `eval_seeded`: `approve`.
  - `eval_changed`: `refused_by_gate` (Rule 1).
- The controlled failure (`1ca2785`): unsigned and forged production records were both refused by Rule 16 alone, and the independent check agreed.
- `python3 -m agent.eval_events eval/held_out`: **10/10** on the frozen held-out set.
- Real `ssh-keygen -Y verify` ran once, on a forged signature, and rejected it (exit 255).

## What did not run

- `python3 -m agent.loop --live`: no HTTP request has been sent from this project.
- `python3 -m agent.approve` on a real proposal, and real `ssh-keygen -Y sign` with the author's key.
- A passing `ssh-keygen -Y verify` on a real signature.
- A production write to `output/approved_shortlist.json`. No real approval exists, and `approvals/` does not exist.
- A stranger run ([`STRANGER-RUN.md`](../STRANGER-RUN.md) is still empty).
