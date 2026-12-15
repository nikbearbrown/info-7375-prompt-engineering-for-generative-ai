# Verdict rules and premortem — draft 1

**Lavanya R · written 2026-12-14, before any code existed.** Kept unchanged as the first version. Revisions go in later files, so the history shows what changed and why.

## 1. Verdict rules

* Pass: The command exits successfully and does what the README says it should. A nonfatal warning can still be a pass, but should be labeled warning if it matters to someone setting up the project.
* Warning: The command succeeds, but its output shows a nonfatal issue worth flagging, such as a deprecation notice or a skipped optional step.
* Fail (documentation defect): The command fails because the README gives an incorrect or incomplete instruction, and the receipt supports that conclusion—for example, it points to a config file that does not exist.
* Unclear: The README does not specify a command or instruction clearly enough to run safely. The tool should not guess; it should report the ambiguity.
* Blocked: The command fails because something outside the README is unavailable, such as a dependency registry outage or an unreachable database service. The receipt should show evidence of that outside problem.

After a fail or blocked step, the checker should continue with later steps that do not depend on it and stop steps that do. It should not try to repair or reinterpret an unclear instruction.

## 2. Premortem prediction

What will go wrong: The checker will label a dependency download timeout as a documentation defect.
Why: A timeout produces a nonzero exit code, and the error may not clearly show whether the README command was wrong or the package registry was temporarily unavailable. Claude could mistake the failure for a bad instruction.
How I’d notice: The report says fail, but the receipt shows a network timeout or registry connection error rather than a problem with the command itself.
