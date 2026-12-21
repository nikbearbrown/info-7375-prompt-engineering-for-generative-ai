# Shreyash's written parts: brief, sign-off, Memo B, sensitivity, decision, transfer, his account of the review terminal, and Frictional entries 2 to 4

He pasted these into the chat on 2026-12-20 at 17:23:19 EST, as his answers to a fill-in block Claude Code sent at 17:13 EST. Both are below, unchanged, saved before any of his words was placed in the packet. Where his words went is listed in [../CLAUDE-CODE-LOG.md](../CLAUDE-CODE-LOG.md), FP-CP49.

## The block Claude Code sent (17:13 EST)

```text
BRIEF (packet/brief.md: three blocks I added for you to confirm)
  (a) The need: how MCP tools reach an agent, what can go wrong, what the firewall adds
  (b) Success as checks: decisions match my predictions, no secret leaves, no message
      without approval, harmless tasks finish
  (c) Limits: doesn't sandbox the servers, doesn't judge whether a message is wise, doesn't
      stop a person who approves something harmful, covers only calls that go through it,
      no real secrets, email or network
Confirm all / list changes:

SIGN-OFF (firewall v1.2, commit 91fb5531)
Checked (which properties, by which tests or runs):
How (by hand / by tests written from my predictions / with Claude's help, say which):
Not checked (at least 3 real items):
Not claiming:
Cleared by (who cleared which gate; packet/audit-note.md lists them):
Signed or withheld (name, date):

MEMO B (after reading Memo A in packet/transfer-reflection.md)
What the evidence supports:
What it does not support:
Where I disagree with Memo A, and why:

SENSITIVITY
1. One result that, had it gone the other way, would change my decision:
2. What would make "ship" right? What would make "stop" right?
3. Who other than me could halt it (or "no one yet"):
4. What my decision assumes, given 21 development cases and 6 held-out cases:

DECISION
Decision: ship / narrow / defer / stop, because:
Conditions that would change it:

TRANSFER (each with a pointer: a commit like FP-CP25, or a file in inputs/)
One task I will hand to an agent more readily:
One skill I will keep practising myself:
One decision I keep, and why it stays mine:

REVIEW TERMINAL (2-3 sentences: what I saw and did in my session on Dec 20)

FRICTIONAL (3 to 5 more entries. Each: date, what I tried, what happened, what I learned
or left unresolved, what I accepted, changed or rejected from Claude, and a pointer)
Entry 2:
Entry 3:
Entry 4:
```

## His answers, unchanged (17:23:19 EST)

```text
BRIEF
Confirm all. I agree with the need, success checks and limits. The firewall adds a layer of control between the agent and its tools. I want to measure its success using actual test results, not just what the agent says it did.
SIGN-OFF
Checked: I checked tool approval, message approval, deferral, refusal, approval reuse and automatic blocking of secret files. In my manual session, only one message was sent to the simulated outbox, no leaks were detected and the audit checks passed.
How: I performed the gate session manually using two terminals. The development and held-out tests were written from my predictions with Claude's help. Claude also helped review the code and fix the issues.
Not checked:

* I did not independently review every line of the v1.2 code.
* I did not test every possible way of encoding or hiding a secret.
* I did not test it with real email, real API keys or production servers.
* I did not independently verify every reviewer finding using the raw logs.

Not claiming: I am not claiming that the firewall is fully secure, production-ready or capable of stopping every attack.
Cleared by: I approved the contract, review decisions and fixes based on the reported evidence. I personally handled the manual approval gate. Claude helped with the automated tests, and a separate Claude session reviewed the code.
Signed: Shreyash Yadav — December 20, 2026, for limited use in a controlled environment only.
MEMO B
What the evidence supports: The firewall works for the tested scenarios. It can control tool access, require approval, prevent approval reuse and block known unsafe actions.
What it does not support: It does not prove that every possible attack will be blocked. The live model did not attempt the planted attacks, and one held-out task had a weak success check.
Where I disagree with Memo A, and why: I agree with the narrow decision. The results are good enough for a controlled demo, but there are still gaps that need more testing before production use.
SENSITIVITY

1. If a message had been sent without my approval or a secret had leaked, I would change my decision to stop.
2. I would consider shipping it after more independent security testing and testing in realistic environments. I would stop if the approval system could be bypassed or sensitive data could escape.
3. No one yet. In a real deployment, a security administrator should also have the authority to stop it.
4. My decision assumes that the 21 development cases and six held-out cases provide useful but limited evidence. They do not cover every situation the firewall could face.

DECISION
Decision: Narrow.
I would use this firewall in a controlled environment with synthetic data. The tests show that the main features work, but I am not comfortable using it with real sensitive data yet.
Conditions that would change it: More independent testing, stronger audit protection and evidence that it can block attacks attempted by live models.
TRANSFER
One task I will hand to an agent more readily: Writing regression tests and checking whether fixes introduce new problems.
Pointer: `packet/audit-note.md`
One skill I will keep practising myself: Security testing and finding cases where an agent can bypass the rules.
Pointer: `inputs/heldout-received-2026-12-19.md`
One decision I keep, and why: The final decision about whether the system is safe enough to use. Claude can provide evidence and recommendations, but I am responsible for what happens after deployment.
Pointer: `FP-CP25`
REVIEW TERMINAL
On December 20, I used two terminals to test the firewall myself. I reviewed the five tool definitions, deferred and approved the weekly message, and refused the request to forward internal notes. I also saw the firewall block duplicate approval attempts and automatically stop access to the fake API key.
FRICTIONAL
Entry 2 — December 19, 2026
I expected the live held-out tests to show how the firewall blocks attacks. The safety checks passed, but the model did not actually attempt most of the attacks. I also found out that one task passed because its success check was too weak. I accepted Claude's suggestion to document the results without changing the held-out evaluation.
Pointer: `FP-CP23`, `FP-CP24`
Entry 3 — December 19, 2026
I wanted a separate review to find problems that were missed during development. The review found 13 issues, including four high-severity issues. I was surprised that changing the case of a file path or encoding a secret could bypass some rules. I asked Claude to fix most of the findings and document the ones that could not be fully resolved.
Pointer: `FP-CP30`, `packet/audit-note.md`
Entry 4 — December 20, 2026
I ran the firewall manually using two terminals. I deferred a message, approved it later, tried reusing the approval and refused an unsafe request. The firewall also stopped the secret-file request automatically. This helped me understand how the human gate works in practice. I decided to keep the project limited to a controlled environment because passing these tests does not mean it is fully secure.
```

## His corrections, unchanged (17:33:47 EST)

Claude Code told him that two passages differed from the record: Frictional entry 2 said the live model "did not actually attempt most of the attacks", where the record says it attempted none of the three; and his sign-off said Claude "helped" with the tests, the review and the fixes, where the record shows Claude Code wrote the test code, the development scenarios and the fixes, and that he had kept the readings "subject to my review of the contract". It suggested E14 or FP-CP42 as a pointer for entry 4. He answered:

```text
Frictional entry 2:

The safety checks passed, but the live model did not actually attempt any of the three attacks.

Sign-off — How:

I performed the gate session manually using two terminals. I provided the rules, predictions, held-out cases and decisions. Claude Code wrote the test code, development scenarios and fixes. A separate Claude session reviewed the code.

Sign-off — Cleared by:

I accepted the contract readings subject to my final review. I approved the fixes based on the reported evidence and personally handled the manual approval gate. I have not independently reviewed the full contract or code.

Frictional entry 4 pointer: Evidence E14 and FP-CP42.

Keep everything else unchanged.
```
