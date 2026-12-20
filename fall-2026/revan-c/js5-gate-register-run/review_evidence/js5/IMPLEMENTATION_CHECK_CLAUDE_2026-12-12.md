# JS5 gate implementation: what ran (Claude, 2026-12-12)

Claude wrote `js5_gate.py` and `js5_independent.py` against the tests committed at `a1468f9`. Before writing them, Claude read those tests. Neither the tests nor the contract were changed.

## Results

| Check | Command (from `js5-gate-register-run/`) | Result |
|---|---|---|
| Contract tests | `../.venv/bin/python -B -m pytest -p no:cacheprovider -q test_js5_contract.py` | 86 passed (the baseline in `initial-pytest.txt` was 3 passed, 83 import errors) |
| Repository suite | `.venv/bin/python -B -m pytest -p no:cacheprovider -q` (repo root) | 240 passed |
| Real historical proposal | `../.venv/bin/python -B js5_gate.py build --out <scratch>/proposal.json` | 2 cards, `klaviyo:8041054003` and `klaviyo:8199437003`. Counts 241/243, present 181/183, reasons hard_rule_reject 237, below_threshold 1, absent 1, sponsorship 2. Fingerprint `ea169355fecfe1035871e68fd29d7b148f9bdd705e6be3234af93bbbd7d1a88d` |
| Independent reader | `../.venv/bin/python -B js5_independent.py <scratch>/proposal.json` | discrepancies: none. The A07 excerpt was found in the saved Klaviyo body |
| Python 3.9.6 | `python3` | the same fingerprint |

The proposal was written only to Claude's scratch directory. No `runs/` file and no `decisions.jsonl` exists. No live or owner review has happened.

## Deliberate breaks (scratch copies, 14 one-line changes)

12 of the 14 changes were caught. Two survived:

- **`display_changed` removed:** survived. After the prompt, an edit to the displayed card also changes the fingerprint, so `fingerprint_mismatch` still refuses. The check is redundant on the tested paths.
- **onsite allowed in historical rows:** survived. `test_invalid_batch[historical-onsite]` raises from the snapshot pin check before the schema check matters. This is T1 in `TESTS_CHECK_CLAUDE_2026-12-12.md`, now confirmed. The implementation still rejects it, as a schema error.

Caught: fingerprint comparison removed, gate title comparison removed, escalate ordered after defer, expiry made inclusive, "half" made `<=`, approval kept after a log write failure, prompting after a failed display, checker title comparison removed, duplicate JSON keys accepted, budget raised to 3, gate item comparison removed, checker snapshot hash check removed.

## Implementation choices the contract left open

- Dataset (historical or seeded) is decided from the **source path**: the pinned `snapshot.jsonl` means historical. It is never read from the proposal's own scope.
- `supplied_digest` is logged only when it is a well-formed 64-hex value, including a wrong one (T3). Free text is logged only as a category such as `unrecognized`.
- A log write failure turns an approval into `deferred` with `log_write_failed`.
- Display-time deferrals (empty or oversized queue, no terminal) also end without a prompt.
- The live console defers with `terminal_unavailable` unless stdin and stdout are TTYs.
- The readable column in the display replaces control and bidirectional-override characters with `\uXXXX`. The escaped column is the JSON string.
- The checker does not compute the fingerprint, so it shares no encoding code with the gate (T4). It does share the selection rules from APPROVAL.md and the facts from JS4 memory.

## Before the owner review

- `decisions.jsonl` is classed as personal in REGISTER.md, but it isn't in `.gitignore`, so a broad `git add` would commit it.
- The live command is `../.venv/bin/python js5_gate.py review`. It needs a real terminal and the window 2026-12-12T05:00Z – 2026-12-14T05:00Z.
