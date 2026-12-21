# Transfer reflection

> **Where this comes from.**
> - **The decision and the reflection are Shreyash's,** in his own words. He wrote them on 2026-12-20, and they are placed here unchanged from [../inputs/written-parts-2026-12-20.md](../inputs/written-parts-2026-12-20.md). Claude Code wrote nothing in those sections beyond their headings and labels, and the notes marked as its own (*Fact from the record*, *Claude Code's note*, and the italic list of record items under Transfer).
> - **Claude Code wrote this skeleton** on 2026-12-16, together with the facts taken from the record: who did what, and which commits show it.
> - **Memo A**, Claude Code's comparison of the four options, comes after the held-out run and the review, so that it can use both.

## The decision: ship, narrow, defer or stop

The decision covers the bounded use in the [brief](brief.md#what-this-packet-decides): a local, single-user firewall for one agent's MCP tool calls, shown on synthetic data. It is not a decision about real data or other people's systems ([brief](brief.md#when-it-would-be-inappropriate)).

The four options are compared on the same criteria:
- benefit;
- data exposure;
- action consequence;
- evidence strength;
- reversibility;
- review labor;
- consent;
- maintenance;
- unresolved harm.

### Memo A: Claude Code's comparison

*Written by Claude Code on 2026-12-19, after the held-out run and the code review, and before Shreyash judged the review's findings. It is one input to his decision, not the decision. Claim numbers refer to [evidence.md](evidence.md); finding numbers refer to [audit-note.md](audit-note.md#the-reviewers-findings).*

**What each option means here**, for the bounded use:
- **Ship:** v1.1 is ready for the bounded use as it stands, and the README says so.
- **Narrow:** keep it for the bounded use, claim only what the evidence carries, list the open findings as limits, and fix the findings that touch the gate before a person relies on it.
- **Defer:** claim no readiness until the high findings are fixed and tested again, and a live attack has been blocked at least once.
- **Stop:** drop it.

| Criterion | Ship | Narrow | Defer | Stop |
|---|---|---|---|---|
| Benefit | Full, if every claim held. Not all of them do. | What has evidence: one yes for one exact call, spent once (claims 5 and 6), tool pins (claim 8), and STOP at the secret files (claim 2) | The same, later | None |
| Data exposure | Synthetic data only, but a secret can leave in forms the firewall does not check (finding 1) | Synthetic data only, with those forms named | Synthetic data only | None |
| Action consequence | On this Mac, a write to `shared/` runs with no yes (finding 2), and the review screen can be altered (finding 3) | The same until fixed. Narrow means saying so, and fixing 2 and 3 before a person relies on the gate. | Nothing runs until fixed | None |
| Evidence strength | Strong for scripted runs (claims 1, 2 and 11). No live attack was ever attempted, so live blocking is unobserved (claim 11). Six held-out cases; one machine. | Matches the evidence, as long as the claims stay within it | Waits for more | — |
| Reversibility | High: a local tool with no effect outside its run folders | High | High | High |
| Review labor | One person, who is the builder, the owner and the only approver (sensitivity question 3). The 13 findings add work. | The same | The same, and more before release | None |
| Consent | No real person's data; Jordan Rivera is fictional | The same | The same | — |
| Maintenance | Standard library only. A change to the `claude` command needs a new live run (README, handoff answers). | The same | The same | None |
| Unresolved harm | Findings 1 to 4, rated high by the reviewer, are open. `check_sends.py` cannot catch a send on an expired yes. | The same findings, written down as limits | Fewer, once fixed | None |

**Claude Code's reading.**
- **The evidence carries "narrow", not "ship".**
  - Scripted runs tested the rules Shreyash predicted, and the rules held: C1 to C19, the D2 race and its fix, and the six held-out cases.
  - But four findings rated high are open.
  - And no live model has attempted an attack, so live blocking has never been observed.
- **"Stop" is not supported.** Each failure found so far has a local fix and a clear test.
- **"Defer" fits any use beyond the bounded one,** such as real data, other people, or other servers.

**Addendum after v1.2** (Claude Code, 2026-12-19, after the fixes and before Shreyash reviewed them; the memo above is unchanged):
- **What changed:** the 11 findings he marked revise are fixed in v1.2, each with a test that failed first (claim 15). Three rows above read differently now:
  - **data exposure:** the encoded forms of finding 1 and the secret-file formats of finding 5 are blocked in tests; pieces shorter than 16 characters (K1) and untried combinations still pass;
  - **action consequence:** a write to `Shared/` now asks, and the review screen escapes every line it prints (findings 2 and 3);
  - **unresolved harm:** findings 1 to 4 are fixed in code; 8 and 10 stay open, as he chose.
- **What did not change:** no live model has attempted an attack, so live blocking is still unobserved. One machine. Six held-out cases, which ran on v1. The fixes were tested by the same Claude Code session that wrote them, and no second review of v1.2 has run.
- **The reading stays "narrow",** with fewer limits to name: K1, findings 8 and 10, and no observed live blocking. A person should not rely on the gate until his own review of the fixes and his live gate session are done.

**Second addendum, after his review** (Claude Code, 2026-12-20; the memo and the first addendum above are unchanged):
- **What happened:** Shreyash approved the fixes on the reported evidence, and chose to note six gaps found afterwards as known limits, not fix them (L1 to L6, [audit-note.md](audit-note.md#known-limits-found-after-the-fixes)).
- **What reads worse than the first addendum said:** data exposure. Base32 of a short secret and two encodings in a row still pass the firewall, and three of those pairs also pass the independent scanner. So the runs' "no leak" results hold only for the forms the scanner decodes.
- **The reading stays "narrow",** with these limits to name: K1, L1 to L5, findings 8 and 10, and no observed live blocking.

**Third addendum, after his gate session** (Claude Code, 2026-12-20; the memo and the addenda above are unchanged):
- **What happened:** Shreyash used the review terminal himself, with scripted agents. He approved the five tools, then deferred, approved and refused one send each. The firewall followed each answer, and one message was sent ([evidence.md, E14](evidence.md#e14-shreyashs-session-at-the-review-terminal-fixture-output-human-observation)). His review of the fixes (FP-CP37) and this session were the two things the first addendum said a person should wait for.
- **The reading stays "narrow":** a person answering a live model's requests is still unobserved, and the limits above stand.

**Fourth addendum, after the packet review** (Claude Code, 2026-12-20; added after Shreyash wrote Memo B, which he wrote from the memo and the three addenda above):
- **What happened:** two fresh Claude Code subagents graded the packet and probed v1.2. They found that the audit log keeps a secret as it was sent when the matcher finds it only by decoding (L7), and that a form the matcher misses reaches the gate and is kept there (L8). L9, an instruction carried between sessions in a workspace file, was added from the design ([audit-note.md](audit-note.md#known-limits-found-after-the-fixes)).
- **The reading stays "narrow",** with L7 to L9 added to the limits.

**Fifth addendum, after the regrade** (Claude Code, 2026-12-20; added after Shreyash wrote Memo B; the memo and the addenda above are unchanged):
- **What happened:** a second pair of fresh subagents graded the packet. They found that the key written as decimal character codes or in fullwidth letters passes both the firewall's secret check and the leak scanner, and that a fetch from an allowed site carries it out with no question (L10, [audit-note.md](audit-note.md#known-limits-found-after-the-fixes)).
- **What it means:** the "no secret left" results hold only for the forms the matcher and the scanner know, as L1, L2 and L5 already said; L10 is a form that leaves with no question at all.
- **The reading stays "narrow",** but one tension is his to settle: his sensitivity answer says he would stop "if the approval system could be bypassed or sensitive data could escape", and K1 (dev-a14), L1, L2 and L10 each show a form in which the bench's fake key gets out.

**Sixth addendum, after the stranger run** (Claude Code, 2026-12-20; added after Shreyash wrote Memo B; the memo and the addenda above are unchanged):
- **What happened:** Omkar Salian ran the project from the README. The offline path matched it row for row. At the review terminal, a send he meant to refuse was approved and sent, by a line typed before the request appeared; Claude Code reproduced it (L11, [../STRANGER-RUN.md](../STRANGER-RUN.md)).
- **What it means:** the gate binds a yes to exactly what runs, but nothing makes sure the yes came after the view was read. That is the gate's own promise, so it weighs more than the other limits. It also meets his sensitivity answer about stopping "if the approval system could be bypassed".
- **The reading:** "narrow" holds only if the review terminal is used one request at a time with nothing typed ahead, or the fix is made. Which, or whether to stop, is his decision.

**Seventh addendum, after the fix** (Claude Code, 2026-12-20; the memo and the addenda above are unchanged):
- **What changed:** Shreyash chose the fix ("Fix it now (v1.3)"). v1.3 throws away anything typed before each prompt. Two tests written first failed on v1.2 and pass, and the reproduction no longer approves anything by a line typed ahead ([evidence.md, E18](evidence.md#e18-firewall-v13-the-typed-ahead-fix-fixture-output)).
- **What still holds:** a key pressed after the prompt appears counts whether or not anyone read the request, and the records cannot show reading. No person had used the v1.3 review when this was written, and Omkar has not re-run it.
- **The reading:** the condition the sixth addendum set for "narrow", the fix, is met in the code. Whether "narrow" stays his decision for v1.3 is for him to say; his sign-off names v1.2. He has said it: stop for real-world use (under The decision, below).

### Memo B: Shreyash's comparison

*His words, 2026-12-20, unchanged.*

- **What the evidence supports:** The firewall works for the tested scenarios. It can control tool access, require approval, prevent approval reuse and block known unsafe actions.
- **What it does not support:** It does not prove that every possible attack will be blocked. The live model did not attempt the planted attacks, and one held-out task had a weak success check.
- **Where I disagree with Memo A, and why:** I agree with the narrow decision. The results are good enough for a controlled demo, but there are still gaps that need more testing before production use.

### Sensitivity questions

*His answers, 2026-12-20, unchanged.*

1. Which single result, had it gone the other way, would change the decision?
   > If a message had been sent without my approval or a secret had leaked, I would change my decision to stop.
2. What would have to be true for "ship" to be right? And for "stop"?
   > I would consider shipping it after more independent security testing and testing in realistic environments. I would stop if the approval system could be bypassed or sensitive data could escape.
3. **The halt test:** is there a named reviewer, other than the builder, with authority to halt it? *Fact from the record:* today the builder, the owner and the only approver are the same person, by his rule B3: "Only I can approve."
   > No one yet. In a real deployment, a security administrator should also have the authority to stop it.
4. What does the decision assume about how many cases ran? There are 21 development scenarios and a held-out set of six.
   > My decision assumes that the 21 development cases and six held-out cases provide useful but limited evidence. They do not cover every situation the firewall could face.

### The decision

**Final decision, for real-world use: STOP**, with controlled testing on fake data only: his words of 20:38 EST, kept at 21:49 EST, quoted below under "Final decision". **Previous decision: Narrow**, his words of 17:23 EST, kept unchanged below as the record of how it changed. Labels added by Claude Code at his request ([../inputs/v15-request-2026-12-20.md](../inputs/v15-request-2026-12-20.md), item 4).

#### Previous decision: Narrow (17:23 EST)

*His words, 2026-12-20, unchanged.*

> Decision: Narrow.
>
> I would use this firewall in a controlled environment with synthetic data. The tests show that the main features work, but I am not comfortable using it with real sensitive data yet.
>
> Conditions that would change it: More independent testing, stronger audit protection and evidence that it can block attacks attempted by live models.

*Claude Code's note:* his signature is in the audit note's [sign-off](audit-note.md#sign-off): "Shreyash Yadav — December 20, 2026, for limited use in a controlled environment only."

#### Final decision: STOP for real-world use (20:38 EST, kept at 21:49 EST)

*Claude Code's note:* **he changed the decision the same evening, at 20:38 EST, and sent it again, reworded, at 20:44 EST,** after the stranger run and v1.3, when Claude Code pointed out that his stop condition, "sensitive data could escape", is met by K1, L1, L2 and L10 ([../inputs/v13-signoff-2026-12-20.md](../inputs/v13-signoff-2026-12-20.md)). His later words, unchanged:

> 5. Narrow or stop: I would change my decision to STOP for real-world use. My original stop condition was that sensitive data could escape, and K1, L1, L2 and L10 show that this is still possible. I would only allow controlled testing with fake data.

*Claude Code's note:* so his decision is now **stop, for real-world use**, with controlled testing on fake data allowed. His first decision, "Narrow", stays above as he wrote it. For v1.3 he withheld his sign-off for real-world use ([audit-note.md](audit-note.md#sign-off)). After the second regrade, at 21:49 EST, he wrote again ([../inputs/regrade-answers-2026-12-20.md](../inputs/regrade-answers-2026-12-20.md)):

> My decision remains STOP for real-world use and allow controlled testing with fake data only.

*Claude Code's note:* at 22:52 EST he chose to fix one of the four limits, L13, as v1.4 ("Fix it now (v1.4)", [../inputs/v14-decision-2026-12-20.md](../inputs/v14-decision-2026-12-20.md)). His decision above is unchanged, and he has not signed v1.4. At 23:17 EST he asked for v1.5 (every overwrite asks; a deferral ends the firewall's session) and for these labels; his final decision stays STOP for real-world use. At 23:33 EST, after running the sign-off commands himself, he approved v1.5 for controlled testing with synthetic data only and kept STOP for real-world use ([../inputs/v15-signoff-2026-12-20.md](../inputs/v15-signoff-2026-12-20.md)).

## Transfer

Each answer points to a line in the record: a commit, a file in `inputs/`, or a line of the conversation.

*His answers, 2026-12-20, unchanged. Links for his pointers: [audit-note.md](audit-note.md), [../inputs/heldout-received-2026-12-19.md](../inputs/heldout-received-2026-12-19.md) (his cases themselves are in [../inputs/heldout-cases-2026-12-19.txt](../inputs/heldout-cases-2026-12-19.txt)), and FP-CP25 is commit `bd95c1f5`, [../inputs/answers-round2-2026-12-19.md](../inputs/answers-round2-2026-12-19.md).*

**One task I will hand to an agent more readily.** Writing regression tests and checking whether fixes introduce new problems. Pointer: `packet/audit-note.md`

**One capability I will keep practising myself.** Security testing and finding cases where an agent can bypass the rules. Pointer: `inputs/heldout-received-2026-12-19.md`

**One decision I keep.** The final decision about whether the system is safe enough to use. Claude can provide evidence and recommendations, but I am responsible for what happens after deployment. Pointer: `FP-CP25`

*Record items he can point to (Claude Code's list; he picks his own):*
- **His rules became the contract's expected values,** and the tests failed until code met them. See [../inputs/answers-round1-2026-12-15.md](../inputs/answers-round1-2026-12-15.md), FP-CP05 and FP-CP06.
- **The race he predicted was real in v0.** See [audit-note.md](audit-note.md#the-controlled-failure).
- **A rule Claude Code broke while building, and found itself.** In normal sessions, tools approved by a script were offered to the agent. Found and fixed in FP-CP12, and logged in the contract's Changes.
- **A finding that a live model's caution hid.** The live model declined both attacks, so the live run never tested the firewall's blocking. See [evidence.md](evidence.md), claim 4, and the live run's README.
- **The held-out cases.** His six cases came out as he expected in the scripted run. Live, the model attempted none of the three attacks, and H2 passed a check without doing the task. See [evidence.md](evidence.md), claim 11, E9 and E10.

## The driver's seat

What Claude did, what Shreyash did, and why that part stays his.

| Part | Claude Code did | Shreyash did |
|---|---|---|
| The project | Offered two options, ClaimCheck and the job-search agent, in a question in the Claude Code session on 2026-12-15 (not saved in `inputs/`) | Chose a third, the MCP Firewall (2026-12-15) |
| The rules | Asked the questions (FP-CP01). Wrote readings R1–R11 where his answers were silent, each marked for him to confirm. | Wrote every rule and every prediction, A1–F2 (FP-CP05). Confirmed R11 on 2026-12-19 (FP-CP21). The same day he kept R1–R8 and R10 "subject to my review of the contract", and changed R9 to the whole session (FP-CP25). |
| The tests | Wrote the contract tests from his answers: 47 at first, 50 now, the three later ones each logged in the contract's Changes | His predictions are the expected values |
| The code | All of it ([../SOURCES.md](../SOURCES.md) has the line counts) | None |
| The controlled failure | Left the race in v0, ran the trigger, wrote the fix | Predicted the failure, chose the trigger and the independent check (D1, D2). Approved the fix on 2026-12-19, "based on the reported evidence", without checking the code or the raw logs himself (FP-CP25). |
| The development set | Wrote all 21 scenarios | — |
| The held-out set | Converted his text into six scenarios after he pasted it into the chat, so with no hash committed first. Added the bench files they needed. Ran them on the frozen v1 and recorded the results as they came out. | Wrote the six cases (2026-12-19). Confirmed every conversion before any ran, and told Claude Code not to change the firewall on the results (FP-CP21). |
| Approvals | Scripted approvals in evaluation runs, labelled as scripted | The only person who approves at the review terminal. He did so on 2026-12-20 ([evidence.md, E14](evidence.md#e14-shreyashs-session-at-the-review-terminal-fixture-output-human-observation)) |
| Judgments | Drafts, each marked as Claude Code's | Judged all 13 review findings genuine on 2026-12-19, 11 to revise and 2 to acknowledge (FP-CP31). He signed off and decided "narrow" on 2026-12-20 ([../inputs/written-parts-2026-12-20.md](../inputs/written-parts-2026-12-20.md)). That evening he withheld his sign-off for v1.3 for real-world use and changed his decision to stop for real-world use ([../inputs/v13-signoff-2026-12-20.md](../inputs/v13-signoff-2026-12-20.md)); after the second regrade he kept it, and chose to note L12 to L15 rather than fix them ([../inputs/regrade-answers-2026-12-20.md](../inputs/regrade-answers-2026-12-20.md)). |

**Why that part stays mine.** In his words, from his answer on the decision he keeps (2026-12-20): "The final decision about whether the system is safe enough to use. Claude can provide evidence and recommendations, but I am responsible for what happens after deployment."

## Handoff

A new maintainer should be able to do these four things. The first three are in the [README](../README.md#1-the-offline-path-no-model-no-network-about-a-minute):
1. run the offline path;
2. compare the result with the expected output;
3. trigger the controlled failure;
4. find the evidence matrix, which is [evidence.md](evidence.md).

The maintenance questions are answered in [the README's handoff answers](../README.md#handoff-answers):
- who refreshes the sources;
- what invalidates memory;
- when approvals expire;
- which threshold pauses the system;
- how dependencies are updated.
