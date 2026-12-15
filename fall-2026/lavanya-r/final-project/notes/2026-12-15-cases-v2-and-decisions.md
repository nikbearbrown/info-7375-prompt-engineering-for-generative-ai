# Test cases 11–13 and two decisions

**Lavanya R · written 2026-12-15, before any verdict code existed.** Adds to [version 1](2026-12-14-signals-and-cases-v1.md). Cases a–c below are numbered 11–13 in the tests.

### Three test cases to add

| Case | Setup | Expected result |
|---|---|---|
| **a. Premortem override** | Claude says **fail** and cites a receipt line containing `ETIMEDOUT`. The code recognizes that network signal. | Override to **blocked**; keep Claude’s original **fail** verdict and the signal in the report. |
| **b. Unsupported by runner** | The README clearly says `sudo apt install ...`, but preflight confirms the runner does not permit `sudo`. | **Blocked**, without running the command; report the README line and runner limitation. |
| **c. Verdict order** | The command exits 0 and prints `WARNING`, but the promised result is missing, with no evidence of an outside cause. | **Fail**: fail takes precedence over warning. |

### Two decisions

1. A **step** is any actionable setup instruction, whether it appears as a command in a code block or as prose. Vague actions such as “set up your database” count too, so they can be marked **unclear**.

2. **Case-insensitive**, matching warning labels and terms as whole signals—so `Warning:` and `Deprecated` match, but harmless text like `0 warnings` does not.
