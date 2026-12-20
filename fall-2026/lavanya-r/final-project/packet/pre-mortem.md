# Pre-mortem

## Lead entry: the failure staged on purpose (written 2026-12-14, before any code)

Lavanya R's prediction, unchanged from [notes/2026-12-14-rules-and-premortem-draft1.md](../notes/2026-12-14-rules-and-premortem-draft1.md):

> What will go wrong: The checker will label a dependency download timeout as a documentation defect.
> Why: A timeout produces a nonzero exit code, and the error may not clearly show whether the README command was wrong or the package registry was temporarily unavailable. Claude could mistake the failure for a bad instruction.
> How I'd notice: The report says fail, but the receipt shows a network timeout or registry connection error rather than a problem with the command itself.

Independent check (added in [draft 2, item 7](../notes/2026-12-14-rules-and-premortem-draft2.md)): a rule-based scan of the receipt for network failure signals overrides Claude's fail.
What happened: [controlled failure](../evidence/controlled-failure/README.md) and the [audit note](audit-note.md).

## Other failures

> The rows below were **added on 2026-12-20, after the build**. They are not predictions. The
> "Detection in code" column was drafted by Claude from the code; **[Lavanya R writes]** the residual-risk column.

| Failure | Detection in code | Owner | Response | Residual risk |
|---|---|---|---|---|
| Invalid Claude reply | `parse_claude_reply` contract; one retry, then blocked (`tests/test_loop.py`) | Lavanya R | step blocked, error recorded | **[Lavanya R writes]** |
| Stale approval (README changed after approval) | fingerprint mismatch refuses the run (`tests/test_gate.py`, `tests/test_batch_gate.py`) | approver | new gate screen | **[Lavanya R writes]** |
| Duplicate action (approval reused) | approval marked used before running | approver | refused | **[Lavanya R writes]** |
| Injection: a README tells Claude what to answer | Claude never decides pass; a fail needs a quote found in the receipt; steps must sit on their cited README line; the gate shows every command. **No injection fixture was run.** | Lavanya R | — | **[Lavanya R writes]** |
| Privacy exposure: host files or variables reach the container or Claude | no mounts, no host env (`tests/test_sandbox.py`); Claude gets README text, output and file names only ([data boundary](data-boundary.md)) | Lavanya R | — | **[Lavanya R writes]** |
| Misleading success: a step "passes" without doing what the README says | promised output must appear; otherwise only exit code 0 is checked | Lavanya R | — | **[Lavanya R writes]** |
| Wrong verdict with a real quote (right evidence, wrong reading) | none in code; the quote check only proves the text exists | Lavanya R | — | **[Lavanya R writes]** |
