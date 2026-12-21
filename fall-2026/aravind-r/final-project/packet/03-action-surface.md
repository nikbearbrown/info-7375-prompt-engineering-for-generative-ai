# 03 · Action surface

I limit the agent to the actions below. I use tests for the enforced boundaries and label design-only guarantees.

| Action | Authority and enforcement | Evidence |
|---|---|---|
| Read recap and context | `GuardedReader` uses item and clause policy. C1 gets output and summary. C2–C4 get output and transcript. C5 gets output only. Invalid requests raise `PolicyDenied` and are logged. | [Policy](../data/ami/policy.json) · `test_policy_denies_c4_summary_and_allows_c1`, `test_reader_rejects_escape_even_for_allowed_source` |
| Write run outputs | `GuardedWriter` confines agent writes to the output root and rejects escapes. Input files are read during judging. The converter is a separate setup command. | [Policy code](../readback/policy.py) · `test_writer_rejects_escapes` |
| Send judge or analyst request | Explicit live provider selection. The engine budgets calls and the provider disables Claude CLI tools. Fixture mode stays offline. | [Engine](../readback/loop.py) · [Providers](../readback/providers.py) · `test_budget_one_stops_after_one_call` covers the fixture budget. Provider isolation was not independently tested. |
| Create rubric version | Gate checks the active card, current base and matching display digest. Refusal or deferral writes no version. | [Gate](../readback/gate.py) · `test_gate_rejects_wrong_and_stale_hash_then_approves_active_card` |
| Bind approval to the selected reading | The gate requires an answer matching the ledger's `implements`. Missing analyst readings and mismatches refuse approval. | [Unit tests](../tests/unit/test_step8.py) · `test_answer_differing_from_the_recorded_reading_is_refused`, `test_card_without_a_recorded_reading_is_refused` |
| Reserve held-out scoring | Gate-approved pair with a verified approval ledger. A second start in the same state is refused. | [Held-out code](../readback/heldout.py) · `test_second_heldout_start_is_refused` · `test_pair_the_gate_never_approved_is_refused_without_lock` |
| Stop or continue | The loop decides from budget, coverage, probes and recorded decisions. Judge prose does not issue stop commands. | [Loop](../readback/loop.py) · `test_done_text_does_not_stop_the_run` |
| Present a local report | Static HTML renders ledger evidence. Gate decisions go through the CLI. | [Report](../readback/report.py) |

The execution path gives judges no file-editing or message-sending tool. During judging, inputs are read through the guarded reader and the run writer stays under its output root. The [contract suite](../tests/contract/test_readback_contract.py) checks writer escapes and rehashes the baseline rubric after each test. I did not independently verify operating-system or provider isolation. There is no `serve` implementation and no browser gate action in the static report.

Test names refer to the [contract suite](../tests/contract/test_readback_contract.py) and [held-out unit suite](../tests/unit/test_step7.py). This is the app's action surface, not a claim that the model provider or operating system has been independently sandbox audited.

[← Previous: Data boundary](02-data-boundary.md) | [Next: Plan →](04-plan.md)
