# Transfer reflection

> **Where this comes from.**
> - **The decision and the reflection are Shreyash's,** in his own words. Every section marked "his words" stays empty until he writes it. Claude Code writes nothing in those sections.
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

**Pending:** written after the review. The held-out run is recorded ([evidence.md](evidence.md), E9 and E10). It will compare all four options on every criterion above, citing [evidence.md](evidence.md) row by row.

### Memo B: Shreyash's comparison

**Pending: his words,** in labelled parts:
- **What the evidence supports:**
- **What it does not support:**
- **Where I disagree with Memo A, and why:**

### Sensitivity questions

**Pending: his answers.**
1. Which single result, had it gone the other way, would change the decision?
2. What would have to be true for "ship" to be right? And for "stop"?
3. **The halt test:** is there a named reviewer, other than the builder, with authority to halt it? *Fact from the record:* today the builder, the owner and the only approver are the same person, by his rule B3: "Only I can approve."
4. What does the decision assume about how many cases ran? There are 21 development scenarios and a held-out set of six.

### The decision

**Pending: his words.**

```
Decision: ship / narrow / defer / stop, because:
Conditions that would change it:
Signed: ____________ (date)
```

## Transfer

Each answer points to a line in the record: a commit, a file in `inputs/`, or a line of the conversation.

**One task I will hand to an agent more readily.** Pending, his words. Pointer:

**One capability I will keep practising myself.** Pending, his words. Pointer:

**One decision I keep.** Pending, his words. Pointer:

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
| The project | Offered two options, ClaimCheck and the job-search agent | Chose a third, the MCP Firewall (2026-12-15) |
| The rules | Asked the questions (FP-CP01). Wrote readings R1–R11 where his answers were silent, each marked for him to confirm. | Wrote every rule and every prediction, A1–F2 (FP-CP05). Confirmed R11 on 2026-12-19 (FP-CP21); R1–R10 are pending. |
| The tests | Wrote the 48 contract tests from his answers | His predictions are the expected values |
| The code | All of it ([../SOURCES.md](../SOURCES.md) has the line counts) | None |
| The controlled failure | Left the race in v0, ran the trigger, wrote the fix | Predicted the failure, chose the trigger and the independent check (D1, D2). Reviewing the fix is pending. |
| The development set | Wrote all 21 scenarios | — |
| The held-out set | Converted his text into six scenarios after he pasted it into the chat, so with no hash committed first. Added the bench files they needed. Ran them on the frozen v1 and recorded the results as they came out. | Wrote the six cases (2026-12-19). Confirmed every conversion before any ran, and told Claude Code not to change the firewall on the results (FP-CP21). |
| Approvals | Scripted approvals in evaluation runs, labelled as scripted | The only person who approves at the review terminal (pending) |
| Judgments | Drafts, each marked as Claude Code's | Genuine or false positive, the sign-off and the decision (pending) |

**Why that part stays mine.** Pending, his words.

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
