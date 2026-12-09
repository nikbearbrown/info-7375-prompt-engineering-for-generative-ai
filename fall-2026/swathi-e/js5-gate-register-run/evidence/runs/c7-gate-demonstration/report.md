# C7b gate demonstration

- **Labels:** Parts A and B: **historical evaluation, simulated clock: not a real approval**. Part C: **real clock**.
- **Run at:** 2026-12-04T21:25:57.725335+00:00 (real time of the run); network blocked; run once.
- **Source:** `evidence/run-records/nov28-run-record.json` (November 28 run record), posting stripe 8128744.
- **Fingerprints:** proposal `461b4fe39200043e64a69fa6b715680df16ddd7e5ab53a8b169130611a97bd14`; changed proposal `8b834eae695540bc80245cc970b1a93388aeb4d6178be0821d26b6c32f26f732`.
- **Code:** unchanged `agent/gate.py` as committed. Script: `run.py` in this folder.

## Part A: positive control (historical evaluation, simulated clock: not a real approval)

- Owner approval at 2026-11-29T12:00:00+00:00 (simulated) with the correct fingerprint, using the phrase evidence saved in the run record.
- Event: **approval** (APPROVED), expiry 2026-11-30T12:00:00+00:00, clock_source `simulated`.
- Check use at +1 hour (simulated): valid **True**, outcome **APPROVED**.

## Part B: F1, one posting changes (historical evaluation, simulated clock: not a real approval)

- Only the title of 8128744 changed (suffix `(changed for F1)`); fingerprint `461b4fe39200043e64a69fa6b715680df16ddd7e5ab53a8b169130611a97bd14` → `8b834eae695540bc80245cc970b1a93388aeb4d6178be0821d26b6c32f26f732`.
- Check use of the Part A approval against the changed proposal: valid **False**, outcome **REFUSE**. Reasons:
  - `fingerprint_mismatch: the approval is for a different proposal`
- Decide on the changed proposal (simulated clock 2026-11-29T13:00:00+00:00): outcome **REFUSE**. Reasons:
  - `stripe 8128744: field_mismatch: title differs from the saved run record`

## Part C: real clock

- Decide on the unchanged proposal at 2026-12-04T21:25:57.727148+00:00: outcome **DEFER**. Reasons:
  - `data_too_old: the oldest source response is more than 48 hours old`
- Check use of the Part A simulated approval under the real clock (F2): valid **False**, outcome **REFUSE**. Reasons:
  - `clock_mismatch: a simulated-clock approval cannot authorize use under the real clock`

## APPROVAL.md predictions vs actual result

| Prediction | Predicted | Actual | Result |
|---|---|---|---|
| Positive control: unchanged proposal under the simulated clock is approved | approval; use valid at +1 hour | event approval (APPROVED); use at +1 hour valid=True (APPROVED) | **held** |
| F1: changing 8128744 and reusing the old approval: the fingerprint changes and the gate refuses | new fingerprint; REFUSE | fingerprint changed=True; check_use REFUSE; decide REFUSE | **held** |
| Real clock: the unchanged November 28 proposal is deferred (data older than 48 hours) | DEFER | decide DEFER | **held** |
| F2: a simulated-clock approval used under the real clock is refused | REFUSE | check_use valid=False (REFUSE) | **held** |

## Audit log

`audit.jsonl` holds 1 line(s). `check_use` and `decide` return results, not events, so only the Part A approval produced an event; the other results are recorded in `report.json`. Each audit line is the gate's event plus `label` and `part` fields.
