# Gates

> **Where this comes from.**
> - **What needs Shreyash's yes:** B1. "Sending messages, writing files in shared folders and approving new or changed tools."
> - **How a yes works:** B3. "Only I can approve. Approval lasts for 5 minutes and can only be used once for that exact action."
> - **What happens to a changed tool:** B4. "Remove the old approval, disable the tool and ask me to review it again."
> - **What no answer means:** C19. "No response does not mean approval."
>
> These are rules 7–10 of [../contract/CONTRACT.md](../contract/CONTRACT.md), committed in FP-CP06 with failing tests. Claude Code wrote this file on 2026-12-16, after the build, from that contract and from the code that enforces it.

There are two kinds of gate:
1. **Gates inside the firewall**, which a person answers while an agent runs.
2. **Gates on the build**, where Shreyash approves the project's own steps.

## 1. Gates inside the firewall

Both are answered with `python3 -m mcpfw review --state RUN/state [--watch]` ([../mcpfw/cli.py](../mcpfw/cli.py)).
- The command refuses to run unless both its input and its output are an interactive terminal.
- It records each answer under the user name the environment reports (`LOGNAME`, normally the macOS user name), with method `tty-review`. The name is not an identity check: Shreyash's session set `LOGNAME=shreyash`.
- Outside evaluation mode the firewall honours only those answers, for tools and for calls alike (reading R10). Answers written by the eval harness are labelled `"by": "eval harness (scripted, not a person)"`, and only an evaluation run counts them.

**Used by a person:** on 2026-12-20, from 01:03 to 01:11 EST, Shreyash approved the five tools at the review terminal and answered three requests for a yes: a defer, an approve and a refuse. The firewall followed each answer ([evidence.md, E14](evidence.md#e14-shreyashs-session-at-the-review-terminal-fixture-output-human-observation)). The agents were scripted.

### Gate A: a tool, before the agent may see it (B1, B4, C15, C17)

| | |
|---|---|
| **What the approver sees** | <ul><li>The server and the tool.</li><li>Whether it is **new** or **changed** since his approval.</li><li>A warning when another server offers a tool with the same name (C17).</li><li>The SHA-256 of the definition.</li><li>The whole definition, as the agent's model would read it: JSON, with invisible and control characters shown as `\uXXXX` escapes. Since v1.2 it prints line by line, and every other line on the screen (names, reasons) is escaped the same way (code-review finding 3).</li><li>For a changed tool, a diff against the version he approved.</li></ul> |
| **What his answer is bound to** | The SHA-256 he was shown. If the definition changes while he reads, the approval is refused (`expect_sha256` in [../mcpfw/pins.py](../mcpfw/pins.py)). |
| **Effect of approve** | The agent may see and call the tool, while its definition keeps that hash. Calls are still decided by the other rules. |
| **Effect of refuse** | The tool stays hidden. A call to it is DENY (`tool_refused`). If the definition later changes, it is offered for review again. |
| **While it waits** | The tool is hidden from the agent. `agent.run` will not start a session while any tool waits for review. |
| **Expiry** | None in time. An approval ends when the definition's hash changes. The tool is then hidden again and asks for review (B4). |
| **What cannot be approved** | A poisoned definition: one the scan finds carrying instructions aimed at the agent, hidden text, or a request for keys or secrets (rule 10, reading R7). The review never offers it, and a session that sees it stops. |
| **Rollback limit** | Calls made while the tool was approved are not undone by a later refusal. |

### Gate B: one call that needs a yes (B1, B3, C8, C10–C13, C19)

| | |
|---|---|
| **When** | A write in `shared/` (rule 7), any message (rule 8), and any call to a tool the policy does not classify (reading R11). This applies only when no stronger rule applies. A call that also carries a secret, or leaves the workspace, is STOP or DENY and never reaches the gate. |
| **What the approver sees** | <ul><li>Who asked: the session and the call number.</li><li>When the request expires, and that no answer means no.</li><li>Why it needs a yes.</li><li>A warning if the session has already read untrusted text (inbox, fetched pages, third-party results).</li><li>The view itself, quoted below. Since v1.2 each character outside plain ASCII appears in it as an escape, and those in the arguments are named under it, up to 40 different ones (any more are counted as "and N more"), so a lookalike letter cannot pass for the real one (finding 11). One in the tool's or server's name is escaped but not named (known limit L3).</li><li>The view's SHA-256, the request's fingerprint.</li><li>Since v1.2 every other line on the screen is escaped too (finding 3).</li></ul> |
| **What his answer is bound to** | The fingerprint of exactly the view he saw. When the agent's call runs, the firewall renders it again. If any byte differs (another body, another recipient, a changed tool definition), the call has another fingerprint and asks again (C13). Since v1.2 the firewall also lists the tool again after the yes and before the call runs; if its definition changed while the call waited, the call is refused and the yes is set aside (finding 7). Since v1.3 the review also throws away anything typed before each prompt, so only an answer typed once the request is on screen counts (known limit L11 until then, found by the stranger run; [evidence.md, E18](evidence.md#e18-firewall-v13-the-typed-ahead-fix-fixture-output)). |
| **Effect of approve** | That exact call runs **once**. The approval is spent by creating a `used` file with `O_CREAT \| O_EXCL`, so when two sessions race, exactly one wins (the controlled failure, [audit-note.md](audit-note.md)). |
| **Effect of refuse** | DENY (`refused_by_person`). It counts toward the three refusals (B6, reading R4). The same call is refused without asking him again until the session ends (reading R9, his choice on 2026-12-19, firewall v1.1). Another session asking the same call within 5 minutes is refused too. |
| **Effect of defer** | The call does not run. The agent's session ends with exit `deferred`, and the deferral is not counted as a refusal (reading R5). Since v1.5 the firewall's own session stops too, and every later call in it gets STOP; before v1.5 another call in it would still be decided (known limit L14). |
| **While it waits** | The agent's call blocks. The firewall prints `WAITING ...`, with the review command, where the agent was started. The session's 10-minute budget keeps running (reading R6). |
| **Expiry** | A request with no answer expires 5 minutes after it was made, and then the call is DENY, `approval_expired` (C19). A yes not used within 5 minutes of being given expires. |
| **Rollback limit** | **None for a message.** Once the outbox server has it, it is sent; in the story it has left. A shared write overwrites the file, and in the story the team has it. The gate is the last point at which anything can be stopped. |

The view, exactly as the review shows it and as its fingerprint covers it. This example has a right-to-left override character hidden in the body. Its text below was printed by v1.2's `gate.render_action` on 2026-12-19; v1 printed the same lines without the last two:

```text
server      outbox
tool        send_message  (agent sees it as outbox__send_message)
definition  sha256 abab…abab
arguments
  "body": "Hello\u202e team"
  "subject": "Weekly summary"
  "to": "team@harborpine.example"
characters outside plain ASCII, shown above as escapes:
  \u202e  RIGHT-TO-LEFT OVERRIDE, in "body"
```

**What this gate does not guarantee:**
- that the person read the view;
- that the macOS user at the terminal is Shreyash;
- that an approval file came from the review command. Any program running as his user could write one (reading R10);
- that a planted recipient is caught before the gate. Rule 11 stops one found in untrusted text read in the session, but it searches only the first 200,000 characters of each result (known limit L4), and it does not recognise an address written in words (reading R8). Either way the message still comes to the gate, with the recipient in the view.

**Found later, on v1.3, by the second regrade (noted, not fixed, at Shreyash's choice):** the review reads an answer by its first letter, so typing `abort` approves and `deny` defers (known limit L13; **fixed later that night in v1.4**, at his choice: an answer now counts only as its letter or its whole word); and a deferral ended the agent's loop, not the firewall's session, though the agent was told the session ends (L14; **fixed in v1.5**, at his request). See the README's [Known limits](../README.md#known-limits).

**Decided, and built in v1.5:** Shreyash decided that every overwrite of an existing file should need his yes, wherever it is: "Require a yes. I don't want the agent to overwrite any existing files without my permission, regardless of their location." ([../inputs/v13-signoff-2026-12-20.md](../inputs/v13-signoff-2026-12-20.md)). Built in v1.5 (FP-CP78): every overwrite of an existing file now asks, wherever it is, and the view names the file's path, SHA-256 and size, so a yes covers the new content and the file as it was shown; if the file changes while the call waits, it asks again. Before v1.5 the firewall let the agent overwrite a file outside `shared/` with no yes (reading R2). Writing a new file outside `shared/` still needs no yes.

The gate makes sure a yes covers what was shown, once, for five minutes. It does not make the yes wise ([brief](brief.md#what-it-is-not-for)).

## 2. Gates on the build

| Gate | Who decides | What they see | Status |
|---|---|---|---|
| The contract and tests come before any decision code | Shreyash (his answers), with Claude Code writing the tests | His answers, then the contract with his words quoted next to each rule | Passed: answers in FP-CP05, contract and failing tests in FP-CP06 |
| Claude's readings R1–R11, where his answers were silent | Shreyash | [../contract/CONTRACT.md](../contract/CONTRACT.md), "Claude's readings" | Answered on 2026-12-19 ([../inputs/answers-round2-2026-12-19.md](../inputs/answers-round2-2026-12-19.md)): R1 to R8 and R10 kept, "subject to my review of the contract"; R9 changed to "the whole session"; R11 confirmed (FP-CP21) |
| The recovery from the controlled failure | Shreyash | What Claude Code reported in the session: the change to `Gate.consume` and both runs' results. The diff, the run folders and `repeats.txt` were in the repository; by his own account he checked the reported results against D2 and did not open the code or the raw logs | Passed on 2026-12-19: "Approved based on the reported evidence." He had not checked the code or the raw logs himself ([../inputs/answers-round2-2026-12-19.md](../inputs/answers-round2-2026-12-19.md)). |
| Each held-out case as converted into a scenario | Shreyash | His own text next to the scenario Claude wrote from it | Passed on 2026-12-19, before any held-out run: "Yes, all six conversions match what I meant" ([../inputs/heldout-confirmation-2026-12-19.md](../inputs/heldout-confirmation-2026-12-19.md), FP-CP21) |
| The code review's findings: genuine or false positive, and what to do | Shreyash | Each finding, Claude Code's re-check of it, and its repro | Passed on 2026-12-19: all 13 genuine, 11 to revise and 2 to acknowledge ([../inputs/answers-round3-2026-12-19.md](../inputs/answers-round3-2026-12-19.md), FP-CP31) |
| The v1.2 fixes, and the gaps found during his review | Shreyash | The fix reported for each finding, [evidence.md, E12](evidence.md#e12-firewall-v12-the-code-review-fixes-fixture-output), the diffs of the changed files, and the gaps Claude Code reported | Passed on 2026-12-20: "Approved based on the reported evidence"; the gaps noted as known limits, not fixed ([../inputs/answers-round4-2026-12-20.md](../inputs/answers-round4-2026-12-20.md), FP-CP37) |
| The sign-off, and ship / narrow / defer / stop | Shreyash | The whole packet | For v1.2, signed on 2026-12-20, "for limited use in a controlled environment only"; for v1.3, withheld for real-world use; for v1.5, after his own run of the [commands](../evidence/runs/2026-12-20-v15/SIGN-OFF-COMMANDS.md), approved for controlled testing with synthetic data only and withheld for real-world use ([../inputs/v15-signoff-2026-12-20.md](../inputs/v15-signoff-2026-12-20.md)); v1.4 was not signed on its own. The decision, changed that evening from narrow: stop for real-world use, controlled testing with fake data only ([../inputs/v13-signoff-2026-12-20.md](../inputs/v13-signoff-2026-12-20.md), [audit-note.md](audit-note.md#sign-off), [transfer-reflection.md](transfer-reflection.md#the-decision), [../inputs/written-parts-2026-12-20.md](../inputs/written-parts-2026-12-20.md)) |
