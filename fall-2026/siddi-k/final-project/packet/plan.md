# plan

*Compiled by Claude on 2026-12-20. The watch run is JS4's plan, unchanged in its steps
([inherited/PLAN.md](../inherited/PLAN.md "expects: ## 1. Steps"), Siddi's budgets in
[§5](../inherited/PLAN.md "expects: ## 5. Budgets")). The gate after it is JS5's, changed for the final project by
Siddi's D3–D8 and the review fixes (D22, D23).*

```mermaid
flowchart TD
  S0[S0 preflight: budgets, memory, claude auth] --> S1[S1 memory v1 from JS3's collection, once]
  S1 --> S2[S2 collect: GET 3 boards, raw responses saved]
  S2 --> S3[S3 diff: new / still listed / not listed]
  S3 --> S5[S5 worker A: rules filter v1.3]
  S3 --> S6[S6 worker B: Claude judge_v1, tools off]
  S5 --> S4[S4 liveness of the selected postings]
  S6 --> S4
  S4 --> S7[S7 claims, each naming its source]
  S7 --> S8[S8 checks, one planted error must be caught]
  S8 --> S9[S9 memory vN+1 only if still at vN]
  S9 --> P[propose: candidates + earlier deferred postings, gate statuses, 17-field fingerprint]
  P --> SH[show: the shortlist, its evidence, earlier signed decisions]
  SH --> SG{Siddi signs in Siddi's own terminal}
  SG -->|approve| CK[check: signature, fingerprint, run, kind, 24 h windows, revokes and holds]
  SG -->|refuse / defer / escalate / revoke| END1[recorded; nothing released]
  CK -->|counts| RC[release: recheck the boards now, liveness and text hash]
  CK -->|does not count| END2[refused and logged]
  RC -->|all live, text unchanged| REL[released file, never overwritten]
  RC -->|blocked| END3[refused and logged; a fresh proposal is needed]
  P -.-> IC[independent check: its own copy of the rules, imports nothing from the agent]
```

## Steps, dependencies and the evidence on each edge

- **S0–S9:** [PLAN.md §1 Steps](../inherited/PLAN.md "expects: ## 1. Steps"),
  [§2 Dependencies](../inherited/PLAN.md "expects: ## 2. Dependencies") and
  [§3 Evidence on the edges](../inherited/PLAN.md "expects: ## 3. Evidence on the edges"). Each step writes its
  evidence under `runs/<run>/` and a line per event to `runs/<run>/trace.jsonl`
  ([js4/run.py](../js4/run.py "expects: Every step writes its evidence under runs/<run>/")).
- **Changed since JS4:**
  - S1 reads JS3's collection from inside this folder (`data/js3-day1/`), and the run reads it before any request
    (review finding 5).
  - The rules filter is v1.3, the D07 fix ([js4/filter.py](../js4/filter.py "expects: filter.v1.3.json")).
- **propose → show → sign → check → release** is the gate:
  [gates.md](gates.md "expects: # gates"). Each command and its exact form: [README.md](../README.md "expects: ## Commands").

## Stop conditions and refusal paths

- **In the run:** [PLAN.md §4](../inherited/PLAN.md "expects: ## 4. Stop conditions and refusal paths").
  - A budget that runs out stops that step.
  - A planted error not caught in S8 stops the run.
  - A second stale memory write stops the run.
  - The stop never depends on the model saying it is done.
- **At the gate** (each one refused, printed and logged in `evidence/refusals.jsonl`):
  - no signed approval for this exact evidence;
  - a proposal older than 24 hours, or an approval older than 24 hours;
  - a signed revoke (permanent), or an unsigned hold not followed by a later signed approval;
  - a time with no timezone;
  - at release, a posting no longer live, or text that changed or cannot be compared.
- **Before signing:** an expired proposal; a key without a passphrase, or one whose protection cannot be
  established.
- **The held-out set:** refused for anything but a final run, and not run again (D14).

Next: [gates.md](gates.md "expects: # gates").
