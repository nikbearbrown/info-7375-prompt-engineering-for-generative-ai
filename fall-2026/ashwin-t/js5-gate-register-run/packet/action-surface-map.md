# 3. Action-surface map

Every command of `python3 -m agent5`, from [agent5/__main__.py](../agent5/__main__.py). "Network" is a GET to the
allow-listed host only; nothing sends, posts, logs in or contacts anyone.

| Command | Reads | Writes | Network | Who must act |
|---|---|---|---|---|
| `run` | config, memory, notes | `runs/<id>/` (raw, trace, report, proposal), `shared/notes.json` | list GETs + a few per-job rechecks | Ashwin starts it |
| `gate show RUN` | the run folder | `gate-proposal.md/.json`, a `shown` event | none | Ashwin starts it and reads the proposal |
| `gate approve RUN …` | the run folder, the gate log | an `approved` (or refused) event | none | **only Ashwin** (A2), with his own statement |
| `gate release RUN` | the approval, the run folder | `release-<utc>/`, `released-shortlist.md`, an event | one per-job GET per posting | Ashwin starts it |
| `eval RUN` | the run, `eval/LABELS.md` | `eval/RESULT.*` (refuses if it exists) | none | — |
| `eval2 RUN` | the run, `eval/LABELS.md`, `eval/LABELS-P4.md`, `eval/inputs/`, `eval/RESULT.json` (to compare) | `eval/RESULT-v2.*` (refuses if it exists) | none | — |
| `eval3 RUN` | as `eval2`, plus `eval/RESULT-v2.json` (to compare) | `eval/RESULT-v3.*` (refuses if it exists) | none | — |
| `failure-trigger RUN` | a copy of the run and log | `failure/…` (SIMULATED) | none (simulated transport) | Ashwin triggers it |
| `change-demo RUN` | a copy of the run and log | `evidence/fingerprint-change-…` (PLANTED) | none | — |
| `claimcheck` | `claims/claims.json`, the records, the documents | `claims/CHECK.md`, `check-result.json` | none | — |
| `approve`/`commit` (JS4's S7) | a run | `approvals/<hash>.json`, `state/memory.json` | none | not used in JS5 (memory stays at revision 1) |

```mermaid
graph LR
  A[run: GET boards] --> B[report + proposal]
  B --> C[gate show]
  C --> D{Ashwin approves?}
  D -- no / not yet / expired --> X[nothing released]
  D -- yes, same fingerprint --> E[gate release: per-job GET]
  E -- changed or 404 --> X
  E -- unchanged, 200 --> F[released-shortlist.md: for Ashwin to read]
```

JS1 compared three action surfaces for one posting: [COMPARISON.md](../../js1-contract-and-watch/action-surfaces/COMPARISON.md).
