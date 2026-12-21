# Verdict rules — draft 3

**Lavanya R · written 2026-12-14, before any code existed.** Answers to three questions raised after [draft 2](2026-12-14-rules-and-premortem-draft2.md): which rule wins when two apply, the evidence for a step that never ran, and whether the independent check flags or overrides. Drafts 1 and 2 stay unchanged.

A. Verdict order

1. Unclear: The instruction is too vague to identify a runnable command.
2. Blocked: The runner cannot execute the command, or the evidence leaves the failure’s cause uncertain; don’t blame the README without evidence.
3. Fail: The README has a confirmed defect, including a promised result that is missing without evidence of an outside cause.
4. Warning: The command succeeds and its promised result appears, but the output contains an explicit warning.
5. Pass: The command succeeds, its promised result appears if one was stated, and there is no explicit warning.

B. Evidence when a step never ran
Use the README line itself plus a recorded pre-run check: for example, the placeholder text, the ambiguous instruction, or the runner’s inability to support the command. Keep that evidence and the reason in the report; don’t invent a receipt.
C. The independent check
Change Claude’s verdict to blocked when the code finds a clear network failure signal. Keep Claude’s original verdict and the signal that triggered the override in the report.
For the warning and network signal lists, build starting lists from the real fixture outputs, then I’ll approve them at the gate.
