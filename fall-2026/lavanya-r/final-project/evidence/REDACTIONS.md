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
