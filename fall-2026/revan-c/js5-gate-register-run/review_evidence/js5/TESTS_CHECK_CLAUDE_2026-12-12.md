# Check of D1/D2 resolution and the pre-implementation tests (Claude, 2026-12-12)

> Edited copy. Bracketed text and the v2 attribution generalize a tool name. The original review is preserved in Git at e7d7569.

**Checked:** commit `a1468f9`: APPROVAL/EVALUATION/PREMORTEM/DESIGN_NOTES changes, `TEST_PLAN.md`, `seeded.jsonl`, `seeded_review.json`, `test_js5_contract.py`, and `initial-pytest.txt`. I changed no checked file. TEST_PLAN says [an OpenAI assistant] wrote the tests; I read them as a reviewer.

## Reproduced

- `shasum -a 256 -c before-v2.sha256` passes for all 12 files, including the two seeded fixtures.
- The JS5 suite collects 86 tests and gives `3 passed, 83 errors`. Every error is a missing `js5_gate` or `js5_independent` module, as `initial-pytest.txt` records.
- The repo's own suite still passes 240 tests. The root `pytest.ini` doesn't collect the JS5 file.

## D1 and D2

- **D1, resolved.** A live console refuses at display without prompting and marks the fingerprint "unevaluated" (`test_display_failure_never_prompts`). A labeled simulation evaluates the supplied fingerprint even when the source check fails (`test_simulated_edited_card`, both cases). The PREMORTEM trial 2 prediction is now reachable.
- **D2, resolved.** Seeded proposals use `seeded_test`/`["seeded"]` with the fixture pinned by the caller, not by the proposal (`test_seeded_scope`, `test_source_drift`). A seeded proposal can't enter the console (`test_seeded_cannot_enter_console`).

## Tests against the contract

I traced each parametrized case's expected outcome by hand against APPROVAL.md v2 and the fixture rows. All the expected values agree:
- the first-reason order (absent before closed, inherited before absent);
- the response table, including `YES`, `yes ` + 64 hex, two spaces, and a well-formed wrong digest;
- the boundary instants;
- exactly half skipped (S1+S5, and S1+S2+S4+S5) vs. below half (S5 alone);
- overflow (all six), and escalate-over-defer / refuse-over-escalate;
- the historical counts: 237 + 1 + 1 + 2 = 241 of 243, 181 of 183.

## Weak spots (none blocks implementation)

### T1 — Bare `ValueError` assertions can pass for the wrong reason (medium)

`test_invalid_row` and `test_invalid_batch` accept any `ValueError`. Two cases are close to guaranteed to pass whatever the schema check does:
- `historical-closed` and `historical-onsite` build a *historical* proposal from `cases.jsonl`. If `build` checks the historical file against its `inputs.sha256` pin, it raises before any schema check runs.
- `mixed` appends a historical row to a seeded file. That row lacks `closed`, so it fails as "missing field" whether or not mixing is detected.

**Suggested fix:** assert the reason, e.g. `pytest.raises(ValueError, match="closed")` or a reason code. For the historical cases, edit a copy of the snapshot *and* pass a matching pin, so that only the schema check can fail.

### T2 — Policy-file drift isn't tested (low)

`test_rehashed_lie[policy]` edits the proposal's `budget`. No test alters the bytes of `APPROVAL.md` or `before-v2.sha256` and expects a refusal. That leaves "verify the manifest and policy against the frozen v2 checkpoint" untested. `test_frozen_bytes` only checks the real files at test time.

### T3 — Logging a well-formed wrong digest (low)

APPROVAL says "Log only the response category and any valid digest". It's unclear whether a 64-hex digest that doesn't match counts as "valid", and no test pins it down. Decide either way. Logging it helps F1, because it records which old digest was presented.

### T4 — What "independent" covers (note)

`test_independent_reader_imports` checks direct imports only. TEST_PLAN already says this. A checker that re-implements the gate's canonical encoding by copying it shares any bug in that encoding.

## For the sign-off

The assignment's "How" line asks for "a test I wrote before reading Claude's code". These tests were written by [an OpenAI assistant] before any gate code existed (the red baseline is in `a1468f9`). The sign-off should say exactly that, not imply you wrote them.
