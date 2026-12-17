# Claude's reference tests (AI-authored)

**Written by Claude (Opus 5.5, `claude-opus-5-5`) on 2026-12-17, at Aditya's request, against
interface v0.5.1 ([daythread/INTERFACE.md](../../daythread/INTERFACE.md)).**

These tests are **not** Aditya's acceptance tests. The course's gate is "the contract and tests
you wrote before Claude implemented" (final-project PDF p.2), and that gate lives in
[`../acceptance/`](../acceptance/README.md). The files here are a separate, explicitly labelled
reference suite for the nine coverage gaps Claude identified on 2026-12-17. They are not
independent of the implementation either: the same assistant will later implement DayThread, and
Chapter 15 warns that "Two Claude prompts sharing the same context are not automatically
independent." Read a pass here as "consistent with Claude's reading of the interface", not as
independent verification.

Run (from `final-project/`):

```bash
python3 -B -m unittest discover -s tests/claude -t . -v
```

Before implementation the behaviour tests error with `NotImplementedError: pre-build stub` at
their first DayThread call. The one real-model test skips with `trained checker not built yet
(pre-build)`. `test_c00_interface_contract.py` passes now, because it checks only the stub's
constants, signatures, exceptions and test doubles.

| File | Gap |
|---|---|
| `test_c00_interface_contract.py` | interface v0.5.1 shapes and test doubles (runs now) |
| `test_c01_combined_conversation.py` | own fall, negated fall and neighbour's fall in one check-in |
| `test_c02_evidence_change.py` | evidence changes invalidate an existing approval |
| `test_c03_snapshot_requests.py` | never-displayed digests and invalid snapshot requests |
| `test_c04_checkers.py` | missing, failed and transient checkers; unscored rows |
| `test_c05_action_policy.py` | unauthorized targets and payload destinations |
| `test_c06_refusal_and_reuse.py` | refusal and snapshot-request reuse |
| `test_c07_paraphrase.py` | genuine paraphrased observations |
| `test_c08_duplicate_execution.py` | duplicate execution across database instances |
| `test_c09_loop_budget.py` | every budget boundary, retry and exhaustion case in INTERFACE §9 |

Every sentence in these files is an acceptance example. It stays out of training and development
data (worksheet D5), and the train/dev leakage check should include these files.
