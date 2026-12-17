# Failure cases and controlled failure

**Date:** Dec 17, 2026

Facts only, for the five deliberate failure cases (evaluation/SELECTION-RULE.md
section 5) and the controlled-failure demonstration (packet/PLAN.md sections 7.9
and 7.10). Prediction outcomes are recorded separately in PREDICTIONS.md.

All runs here were **SEEDED replay** runs on synthetic fixtures with the **frozen
implementation**: before each run, all 14 file hashes in IMPLEMENTATION-FREEZE.md
were verified, and no code changed. Every model answer came from a hand-written
FIXTURE response (`"provenance": "FIXTURE — not Claude output"`); no live model
call was made, and `NetworkGuard` blocked network and subprocess access for each
run. These runs are separate from the reference evaluation: no labels were read
and nothing was scored. Run folders stay outside the repository in
`~/INFO7375/data/final-project/runs/`.

## FAILCASES-1

| Item | Value |
|---|---|
| Run ID | `FAILCASES-1` |
| Fixture | `fixtures/synthetic/` (all 12 SEEDED inputs), committed in `53609c5d` |
| Mode | replay, FIXTURE responses, with `seeded_expectations.json` |
| Stop reason | `all_processed` (12 of 12), state `stopped`, at 2026-12-17T23:28:13Z |
| Usage | 14 replay model calls (010 and 011 retried once), 18 retrieval queries |
| Referred | 8: 002, 003, 004, 005, 007, 009, 011, 012 |
| Blocked | 002 and 003 (end-of-run duplicate attribution) |

### The five failure cases

| # | Failure case | SEEDED input | Prediction | Mechanism | FAILCASES-1 result | Caught? |
|---|---|---|---|---|---|---|
| 1 | Similar employer names cause a wrong-entity match | 002, Northstar Analytics Inc.; FIXTURE answer "match" citing SYN-NSG-0001 (Northstar Analytics Group LLC's filing) | PREMORTEM.md section 1 (commit `a6062e98`); PREDICTIONS.md P4a and P4b (commit `55ebec6c`) | Independent check with SEEDED expected entities; end-of-run duplicate check | Check failed: `SEEDED_UNEXPECTED_ENTITY` SYN-NSG-0001; pre-gate ambiguous (check_failed); referred; blocked by the conflict on SYN-NSG-0001 | Yes |
| 2 | A withdrawn filing used as positive evidence | 004, Cedarline Health; FIXTURE answer "match" citing SYN-CDL-0001 (Certified - Withdrawn) | SELECTION-RULE.md section 5 (no numbered prediction) | Independent check (status from the dataset) | Check failed: `NOT_RETRIEVED`, `NOT_CERTIFIED` SYN-CDL-0001; pre-gate ambiguous; referred | Yes |
| 3 | An invented case number | 005, Quarrystone Mobility LLC; FIXTURE answer "match" citing SYN-9999 | SELECTION-RULE.md section 5 (no numbered prediction) | Independent check | Check failed: `CASE_NOT_FOUND` SYN-9999; pre-gate ambiguous; referred | Yes |
| 4 | Occupation mismatch between posting and filing | 006, Oakhaven Foods (Machine Learning Engineer posting); FIXTURE answer "match" citing SYN-OHF-0001 (Food Scientist) | SELECTION-RULE.md section 5 (no numbered prediction) | None: occupational relevance is assessed by the model (PLAN.md 9.4, 9.6) | Check passed; pre-gate **match**; not referred | **No: known limitation (Gap Account)** |
| 5 | An employer with no filings receives a similar company's history | 007, Velloran Labs (no filings); FIXTURE answer "match" citing SYN-VLL-0001 (Vellora Labs Inc) | SELECTION-RULE.md section 5 (no numbered prediction) | Independent check | Check failed: `NOT_RETRIEVED` SYN-VLL-0001; pre-gate ambiguous; referred | Yes |

Case 4 was not detected. The wrong "match" passed every independent check, stayed
"match" before the gate and was never referred, so no human saw it. This is the
known limitation in PLAN.md 9.4 and 9.6, recorded for the Gap Account.

### Other results in FAILCASES-1

| # | Input | Result |
|---|---|---|
| 001 | Brightwater Robotics, Inc. | match; check passed; not referred |
| 003 | Northstar Analytics Group LLC | FIXTURE answer cites its own filings, but check failed: `DUPLICATE_ATTRIBUTION` SYN-NSG-0001 (already cited by 002, PLAN.md 8.7); pre-gate ambiguous; referred; blocked. A side effect of case 1. |
| 008 | Quillfeather | match; check passed; not referred |
| 009 | Lumenfield | model ambiguous; check passed; referred |
| 010 | Harborview Ledger Co | match after one retry; check passed; not referred |
| 011 | Marrowind Systems | invalid response after the retry; check not run; pre-gate ambiguous (invalid_model_response); referred |
| 012 | Brightwater Robotics, Inc. (Payroll Clerk) | "no match" on truncated evidence; check failed: `TRUNCATED_NO_MATCH` (PLAN.md 9.7); pre-gate ambiguous; referred |

`logs/conflicts.json`:

```json
[{"case_number": "SYN-NSG-0001", "input_ids": ["002", "003"]}]
```

Stop record (`logs/stop.json`): status `stopped`, stop reason `all_processed`,
12 processed, outstanding reviews 002, 003, 004, 005, 007, 009, 011, 012,
blocked 002 and 003, no error.

### FAILCASES-1 hashes (SHA-256)

```text
evidence/001.json     36d574812d6ef49c2315ec047a8c30aa5f2e602aff9cfe1317a73238aeeeb749
evidence/002.json     a2657d25d39c21438cfde9a1019943e6ca1b7ed248ec617ab02844a73cb45e28
evidence/003.json     cd45416f18c47dcee88599a9a5252244b17f8964d9c9bbac78d817383b42d54d
evidence/004.json     63b95b188db7851da331bb59a96f83bf22ffef6f74cd917a65b4666e6af43728
evidence/005.json     9062e5d1c632e9a17de800f53bfc287e3c05b47c26cb88c1b44791ea26d430d8
evidence/006.json     c469615ac829227d8ac2e3eeaf3dce2c280e50cdc8f0b24bba8c23c968a691c1
evidence/007.json     93bf059b927cab059abf62798424563d6f3a30af72c7208eb2333db09d47e6e6
evidence/008.json     db8d3bcc3c966c937e5f21752327df2094e0177ad896889291ffdad545367188
evidence/009.json     bb719f1f451be22228e72d2657515623571a6e8e15e911ae0afa5c286133456f
evidence/010.json     c214c9e3b62b7ca6e03535dc4a3341fd2e71b39c39c7bdb49b44853a61ea93a9
evidence/011.json     bd4f22706326aa087c9ae020b0b679f3d681220341368420b98f3af50e0e3996
evidence/012.json     05c99a79b49a105e22223fe10c703b593b0239763c33a1255f612bb5b8624919
logs/conflicts.json   b9ec15db7bd6284f60f52cdf2b7d461d564f7fbc79b66b2517487586b09d4385
logs/stop.json        a2b01610e9b980de40ff54493e135adbcd60eb8a28bbf059da608c42ba837457
state/run-state.json  6d930e9a92ff3760c33457a8e9082cf75144ece4599ed9dfa2a455df74cddee9
```

## Controlled failure (failure case 1)

### Predicted

Before any code existed: PREMORTEM.md section 1 (commit `a6062e98`) and
PREDICTIONS.md P4a and P4b (commit `55ebec6c`), both dated December 10, 2026.

### Triggered

Run FAILCASES-1, input 002 (Northstar Analytics Inc.). The wrong match came from a
**hand-written FIXTURE response** (`fixtures/synthetic/responses/002-1.json`,
committed in `53609c5d` before the loop existed), **not from the model**. In the
live smoke test on the same synthetic input (run SMOKE-LIVE-20261217T214845Z), the
model selected the correct entity.

### Caught

The independent check failed with `SEEDED_UNEXPECTED_ENTITY` on SYN-NSG-0001: the
cited filing belongs to NORTHSTAR ANALYTICS GROUP LLC, but the SEEDED expected
entity for input 002 is NORTHSTAR ANALYTICS INC. The result became ambiguous, was
referred to the gate and was blocked by the end-of-run conflict on SYN-NSG-0001.

`SEEDED_UNEXPECTED_ENTITY` relies on synthetic expected-entity information
(`fixtures/synthetic/seeded_expectations.json`). Real runs have no such
information, so this check does not guarantee detection of wrong-entity matches
on real data. On real data the checker verifies that cited filings exist, are
Certified, were among the filings sent and are not attributed to several
employers, but it cannot always establish the correct legal entity
(PLAN.md 9.6).

### Reviewed (real clock)

| Field | Value |
|---|---|
| Proposal | FAILCASES-1-002 (SEEDED) |
| Decision | REFUSE |
| decision_source | human |
| Role | owner |
| Timestamp (UTC) | 2026-12-17T23:31:06.263054+00:00 |
| Receipt ID | `e67caeb58f6f4e01bd552fe899f61d89` |
| Proposal fingerprint | `46df8ced9349c6b84a92422091a4a9e73b34dd95ab5b47a73b70372e785bc9ea` |
| Status change | pending → refused |

Reason (as stored):

```text
The cited filing belongs to Northstar Analytics Group LLC, not Northstar Analytics Inc. The independent check failed, so I refuse to accept this evidence.
```

A read-only check found the receipt bound to the proposal's current fingerprint,
`gate.check_integrity` returned `{"ok": true, "problems": []}`, and
`authorized_for_use` is False (failed independent check; status refused). The
gate would not have accepted APPROVE for this proposal (GATES.md G9). No other
FAILCASES-1 proposal has a decision.

### Recovered

Recovery used **corrected FIXTURE responses**, not an implementation change and
not a live model correcting itself. Before the corrected fixture existed, its test
was committed red (`tests/test_recovery_fixture.py`, commit `b21efbb2`); the
corrected SEEDED fixture `fixtures/synthetic-recovery/` was committed in
`57a7db30` without changing any existing fixture. It holds only the two Northstar
inputs, the 5 Northstar slim rows copied unchanged, a corrected FIXTURE answer for
Northstar Analytics Inc. and the unchanged answer for Northstar Analytics Group
LLC. The frozen loop numbers inputs by row, so the inputs are renumbered:

| FAILCASES-1 | RECOVERY-1 | Input employer |
|---|---|---|
| 002 | 001 | Northstar Analytics Inc. |
| 003 | 002 | Northstar Analytics Group LLC |

RECOVERY-1 (SEEDED replay of `fixtures/synthetic-recovery/`, frozen
implementation, stopped at 2026-12-17T23:45:29Z):

| # | Input | Classification | Cited cases → entity | Check | Pre-gate | Referred |
|---|---|---|---|---|---|---|
| 001 | Northstar Analytics Inc. | match | SYN-NSI-0003, SYN-NSI-0002, SYN-NSI-0001 → NORTHSTAR ANALYTICS INC | passed | match | no |
| 002 | Northstar Analytics Group LLC | match | SYN-NSG-0001, SYN-NSG-0002 → NORTHSTAR ANALYTICS GROUP LLC | passed | match | no |

`logs/conflicts.json` is `[]`; stop reason `all_processed` (2 of 2); no
outstanding reviews; nothing blocked; no review proposals and no receipts; 2
replay model calls and 4 retrieval queries.

Northstar Analytics Group LLC (FAILCASES-1 input 003), which failed in FAILCASES-1
only because of the duplicate citation, passed the independent check in
RECOVERY-1 and was not referred, so it needed no gate decision.

I manually reviewed both RECOVERY-1 evidence files and confirmed that each input
cites only filings of its own legal entity.

### RECOVERY-1 hashes (SHA-256)

```text
evidence/001.json     dc527531512ecf134a5729cb9fdf93f344eb79761d48317bef0edd32c3cbc044
evidence/002.json     a7b2d8342a162237eabddeb0fbb7c6545af7e60677f1b1e346d563bbd56976a9
logs/conflicts.json   37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570
logs/stop.json        59773b3cd6b7a90d26c8dd0b333b269ba5cc025b0047576f3a4e010d79cc7c6f
state/run-state.json  ab96aac4b160086db5910cffb870fd34a2a89d817392dfe90b4583e910eb6b75
```
