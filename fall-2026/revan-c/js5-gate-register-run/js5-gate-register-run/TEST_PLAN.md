# JS5 contract tests before implementation

I used an OpenAI assistant to write [the tests](test_js5_contract.py) from the [contract](APPROVAL.md) following the D1/D2 review. Use the project virtual environment from this directory. The root pytest configuration limits automatic discovery to the project's tests directory, so name the file explicitly.

```sh
../.venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=line test_js5_contract.py
```

## December 12, 2026 baseline

The first draft collected 78 cases. Three passed and 75 stopped in setup. Pytest warned about passing an iterator to parameterization. The assistant converted it to a list, fixed a test helper that could read a deliberately missing file too early and added eight cases for submission checks, simulation scope and reuse.

The revised suite returned exit code 1. See the [saved pre-implementation output](initial-pytest.txt). Of 86 cases, three baseline checks passed. The other 83 stopped during setup, 82 at the missing js5_gate import and one at the missing js5_independent import. No gate assertions ran. The checker comparison also needs the gate fixture. These are missing dependencies, not 83 demonstrated behavioral failures. Preserve this baseline when capturing later results.

## Coverage and intended outcomes

Names below omit the test_ prefix. Only the first row ran to completion in the pre-implementation baseline. The [later run](audit_checks.txt) passed all 86 original cases plus eight post-review tests.

|Requirement|Tests|What to check|
|---|---|---|
|Inputs and independent counts|frozen_bytes, historical_baseline, fixture_blind_spots|Pinned bytes, 243 unique IDs, separate labels, S4 and S5 indistinguishable without IDs|
|Selection and scope|historical_proposal, seeded_scope, historical_simulation_scope|Exact counts, cards, evidence hashes and distinct dataset purposes|
|Data validation|invalid_row, invalid_batch, first_reason|Reject malformed batches, preserve one reason per skip|
|Adversarial probes|probe|S4 and S6 are expected mechanical queues and human-label errors. A passing test still leaves both misses to report.|
|Owner decision and priority|response, review_conditions, precedence, boundaries|All response categories, authority, pending checks, UTC edges, half skipped and overflow|
|D1 and F1 mechanics|display_failure_never_prompts, simulated_edited_card|Failed display blocks the prompt. Simulated old and updated digests yield different reasons. No controlled A07 trial here.|
|D2 and separation|seeded_cannot_enter_console, seeded_scope|Seeded scope cannot obtain owner clearance|
|Mutation and reuse|rehashed_lie, source_drift, no_reuse_across_valid_batches|Detect altered fields and stale responses even on valid replacement batches|
|Second check|repeat_checks_after_prompt|Clock, input and displayed card changes, interruption, EOF and simulated confirmation|
|Evidence|append_only_no_replay, log_failure|Separate simulated records, no arbitrary text, no implicit reuse or clearance on write failure|
|Independent comparison|independent_reader_imports, independent_source_comparison|Inspect direct imports and challenge a matching projection and proposal against original JS4 data|

## Interface proposed before implementation

These entry points were specified before implementation. js5_gate.build reads a row file and returns a proposal dictionary. fingerprint and render consume that dictionary. review handles the historical console. simulate takes a pre-supplied response. simulate_console exercises the prompt sequence with a test clock. Both simulation methods must share the decision logic and keep test inputs out of the real console. js5_independent.check returns a list of discrepancies after reading the pinned originals directly.

This baseline predates implementation. I cannot use it to establish that the checker is independent, that the controlled failure was caught, or that I reviewed the recovery. Those claims need separate evidence.
