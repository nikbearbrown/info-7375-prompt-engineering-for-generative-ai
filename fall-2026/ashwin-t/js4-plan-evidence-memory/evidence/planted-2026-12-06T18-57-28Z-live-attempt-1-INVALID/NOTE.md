# Why this first planted-error demo is invalid (diagnosed by Claude Code, 2026-12-06)

**Symptom:** the control, the unmodified `report.md`, failed the audit, although the same audit passed for the same
report during the run (`runs/2026-12-06T18-57-28Z-live/final-audit.json`, 0 failures).

**Cause, a bug in Claude Code's demo code (`agent4/planted.py` at `a5ebe012`):** it called
`run_audit(run_dir, text, proposal)` without the historical JS1 memory. The run itself calls
`run_audit(run_dir, text, proposal, hist_doc)` (`agent4/run.py`). Without it, the audit cannot match the two absence
lines and the historical summary to a memory, so it flagged those 3 lines in every case, including the control.

**Consequence:** "caught=True" was counted as "the audit failed", not as "the audit found the planted change". For
`unit-invented-per-year` and `absence-404-shown-as-200`, the only failures listed are the 3 spurious ones, so those two
"catches" were false. The other cases show their real failure first, but the counting was still unsound. The fixture
test passed because its fixture run had no historical memory.

**Fix (next commit):** load the historical memory named in the run's manifest and check its hash; count a case as
caught only if it has a failure that the control does not have. A new test runs the demo on a fixture run with a
historical memory. The corrected demo is rerun into `evidence/planted-2026-12-06T18-57-28Z-live/`.
