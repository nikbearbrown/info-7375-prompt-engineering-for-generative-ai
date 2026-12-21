# Readback design

## Product

My October pitch asked what happens when a judge and a PM read the same criterion differently. Readback compares two judges, probes stable disagreements and gives the PM a wording choice backed by the recorded evidence. I made the inputs reusable so a team can supply its own rubric and outputs. My evaluation covers AMI meeting recaps only. [Brief](packet/01-brief.md).

## Flow and authority

1. Load the rubric, items, split and clause policy. Only the clause's allowed item context enters its prompt.
2. Score, compare, then regrade splits. Check citations against their allowed source and compare located spans.
3. Classify the split. Only stable differences in wording can produce a card. The ledger records probe, classification, budget and stop.
4. Review the card's question, evidence and exact wording. A person can approve, refuse, defer or rewrite. An approval must match the active display digest and the recorded reading.

The [film appendix](_source/APPENDIX-METHODS-EVAL.md) said Readback would never propose new wording. I changed that rule: an analyst may propose a limited edit, and I decide what wording to approve. The proposal does not write a rubric version by itself. The current gate ties the answer to the reading recorded in the ledger. [Gate design and tests](packet/05-gates.md).

The [static report index](out/index.html) points to the live baseline and the planted runs. Reports explain the stop, the labels, the card and the next available gate action. The CLI remains the interface for decisions.

## Limits

I use the quote check to establish that a citation occurs in the source. It does not determine whether the quote supports the reason a judge gave. The stability rule uses one regrade, so a self-flip prevents attribution for that split but does not establish its cause. [Claims](CLAIMS.md) · [Evidence](packet/07-evidence.md).
