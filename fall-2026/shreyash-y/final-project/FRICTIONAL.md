# FRICTIONAL

## Entry 1, 2026-12-16

I picked this project because AI agents are getting access to more tools, but I don't think we should trust them with every action. I want to build something useful that can stop an agent before it makes a mistake. I expect the hardest part to be finding ways the agent can bypass my rules and making sure the firewall blocks unsafe actions without blocking normal ones.

## Entry 2 — December 19, 2026 (written on 2026-12-20)

I expected the live held-out tests to show how the firewall blocks attacks. The safety checks passed, but the live model did not actually attempt any of the three attacks. I also found out that one task passed because its success check was too weak. I accepted Claude's suggestion to document the results without changing the held-out evaluation.

Pointer: `FP-CP23`, `FP-CP24`

## Entry 3 — December 19, 2026 (written on 2026-12-20)

I wanted a separate review to find problems that were missed during development. The review found 13 issues, including four high-severity issues. I was surprised that changing the case of a file path or encoding a secret could bypass some rules. I asked Claude to fix most of the findings and document the ones that could not be fully resolved.

Pointer: `FP-CP30`, `packet/audit-note.md`

## Entry 4 — December 20, 2026

I ran the firewall manually using two terminals. I deferred a message, approved it later, tried reusing the approval and refused an unsafe request. The firewall also stopped the secret-file request automatically. This helped me understand how the human gate works in practice. I decided to keep the project limited to a controlled environment because passing these tests does not mean it is fully secure.

Pointer: Evidence E14 and FP-CP42.

## Entry 5 — December 20, 2026

I reject Claude's rule that allows files outside shared/ to be overwritten without approval. I believe the user should have control over every file overwrite. What is still unresolved is how to prevent sensitive data from escaping through the remaining security gaps.
