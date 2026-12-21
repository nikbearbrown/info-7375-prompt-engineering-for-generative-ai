# Redactions in saved evidence

On 2026-12-19, by Lavanya R's decision (notes/2026-12-19-answer-key-decisions.md, 6c), the macOS
username in saved terminal and test output was replaced with `USER` before these files were
committed again. Nothing else in these files was changed. Occurrences replaced per file:

```text
 1  evidence/gate/2026-12-15-smoke-decide-terminal.txt
 6  evidence/test-runs/2026-12-15-all-tests-before-code.txt
 4  evidence/test-runs/2026-12-15-loop-gate-tests-before-code.txt
 3  evidence/test-runs/2026-12-15-sandbox-tests-before-code.txt
 2  evidence/test-runs/2026-12-16-baseline-tests-before-code.txt
 2  evidence/test-runs/2026-12-16-batch-gate-tests-before-code.txt
 2  evidence/test-runs/2026-12-16-score-tests-before-code.txt
```

## 2026-12-20

- `evidence/gate/2026-12-20-dev-batch-c-decide-terminal.txt`: username → USER (2 prompt lines)
- `evidence/gate/2026-12-20-heldout-decide-terminal.txt`: username → USER (2 prompt lines)

- `evidence/test-runs/2026-12-19-file-listing-tests-before-code.txt`: username → USER (14)
- `evidence/test-runs/2026-12-19-tests-after-recovery-and-d04-fix.txt`: username → USER (6)
- `evidence/test-runs/2026-12-19-signal-additions-tests-before-code.txt`: username → USER (7)

- 2026-12-20: Mac username replaced with `USER` in `evidence/test-runs/2026-12-20-seal-windows-test-before-fix.txt` and `evidence/test-runs/2026-12-20-tests-after-seal-windows-fix.txt` (Python traceback paths), by decision 6c.
- 2026-12-20: the stranger tester's Windows username replaced with `TESTER` in `evidence/stranger-run/2026-12-20-windows-terminal.txt` (PowerShell prompt paths).
