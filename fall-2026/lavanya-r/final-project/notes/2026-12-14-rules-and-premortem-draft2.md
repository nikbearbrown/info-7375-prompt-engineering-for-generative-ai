# Verdict rules and premortem — draft 2

**Lavanya R · written 2026-12-14, before any code existed.** Answers to the seven gaps found in [draft 1](2026-12-14-rules-and-premortem-draft1.md) (pass vs warning, promised result, ambiguous cause, steps that did not run, unclear vs not runnable, unreachable dependency, independent check). Draft 1 stays unchanged.

1. Pass vs. warning: If the command exits 0 and its output contains an explicit warning or deprecation notice, label it warning—even if it succeeds. Otherwise, label it pass. The rule should not depend on someone deciding whether the warning “matters.”
2. Promised result: If the README promises an observable result and it does not appear, label the step fail. If the README promises nothing, exit code 0 is enough for pass, unless the output contains an explicit warning.
3. Ambiguous cause: Use blocked when the receipt does not show whether the README or an outside service caused the failure. That avoids calling the README wrong without evidence; the report can say the cause is uncertain.
4. Steps that did not run: Show them as not run, with the step that stopped them. That is an execution status, not a verdict. The gate should show dependencies for review; by default, each step depends on the previous one unless marked independent.
5. Unclear vs. not runnable: Use unclear when the instruction is too vague to interpret. Use blocked when it is clear but the runner cannot execute it safely or lacks the needed capability, such as DBeaver, AWS credentials, or `sudo`. A literal placeholder where a real value is required—like `<repository-url>`—is a fail because the README is incomplete.
6. Unreachable dependency: Keep it blocked if it is unreachable during this run. One run cannot establish whether it is temporarily down or permanently gone; that is a known limit.
7. Independent check: A rule-based check can scan the receipt for clear network failure signals—such as DNS errors, connection timeouts, or registry 5xx responses. If Claude labels that receipt fail, the checker can flag the verdict as unsupported or change it to blocked.
