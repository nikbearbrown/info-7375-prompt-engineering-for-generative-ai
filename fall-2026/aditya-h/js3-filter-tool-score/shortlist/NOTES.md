# The source-grounded shortlist: relevance versus entailment, and the abstention rule

[`SHORTLIST.md`](SHORTLIST.md) lists all 64 postings kept by `filter-v1.2` from the 2026-11-30 collection. Every claim carries a label (supported / contradicted / insufficient) and the verbatim sentence behind it. The labels come from `evidence.py`, implementing FILTER.md §2.

| claim | supported | contradicted | insufficient |
|---|---|---|---|
| C1 product-family role | 64 | 0 | 0 |
| C2 in the US | 64 | 0 | 0 |
| C3 the work involves ⟨topic⟩ | 106 | — | **52** |
| C4 Maya's ~2–3 years fits | **2** | **47** | 15 |

**Reading the table:**
- **52 of 158 topic claims aren't entailed** by the text, even though every one of those words scored a point.
- **47 of 64 kept postings state a minimum experience that contradicts the persona.** The filter keeps them, because years aren't a filter rule (FILTER.md), so the shortlist is relevant on *words* and contradicted on *fit*.
- That's the main honest finding of the shortlist: **a relevant posting is not a posting the evidence says Maya fits.**

## Relevance is not entailment: one case

**#62 "Staff Product Manager, Custom Objects"** (`greenhouse/stripe:8315951`) was kept at **exactly the threshold**: role 3 + 1 topic = 4.
- **Its only topic point is `payments`.** The only sentence containing it is Stripe's company description: "Millions of companies—… use Stripe to accept payments, grow their revenue, and accelerate new business opportunities."
- So C3 "the work involves payments" is **insufficient**. The word made the posting *relevant* to the filter, but the text doesn't say the *job* involves payments.
- Its C4 is **contradicted**: "Minimum requirements 12+ years of product management experience".
- Remove the one false-friend word and this posting would have been rejected. The filter matched the words; it didn't establish the claim.

**Claude Code made the same distinction when asked.** The prompt, saved in `runs/mcp/claude-code-session-prompt.txt`, asked whether the payments claim is supported. After calling `score_posting`, it reported (2026-11-30): *"The only mention of payments is in Stripe's company boilerplate … which describes the company and not the Staff PM, Custom Objects role itself."*

## The abstention rule

The agent says **"I cannot tell"** in two cases, chosen by Aditya:
1. **The posting has no text.** It's then neither scored nor rejected, and goes to a separate cannot-tell list.
2. **The posting states no years requirement.** C4 is then labeled insufficient and the statement reads "I cannot tell whether …".

In this collection, case 1 never happened (all 2,736 postings had text). It's tested by `WrongVersion3_NoTextIsCannotTell` and the second wrong-version-3 test.

## A counterexample that exposes the rule's limits

**#63 "Product Manager, Seller Experience"** (`greenhouse/anthropic:5477601008`):
- The agent **abstained**: C4 says "I cannot tell … the posting states no years requirement".
- **But the posting does state one:** "You might be a good fit if you have **8+ years in product management**, including ownership of complex internal or enterprise products." The right label is **contradicted**.
- **Why the rule missed it:** it looks for a years number only in sentences that contain the word "experience", and this sentence says "in product management" instead. So the abstention rule abstained when the text *did* contain the answer.
- **Two other kept postings fail the same way:** "Product Manager - Payments Experience, Bridge" ("6-10+ years in product management") and "Product Manager, Safeguards (Generalist)" ("5+ years in product management").
- **The limit, stated plainly:** "I cannot tell" is only as good as the pattern that decides whether the text tells. Here it's a cue word, so abstention can hide a contradiction.
- **Not fixed:** a broader years pattern would need its own false-friend audit, e.g. "5 years of runway" or "founded 8 years ago". It's recorded as an unresolved limit.

## The evidence rule has its own false friend

C3's "sentence about the role" test is a cue-word list, and `you` is on it. So a sentence that addresses the reader but isn't about the job counts as a role sentence. Example from the random spot-check draw, #5 "Senior Product Engineer, Education": the code labels "the work involves AI" **supported** from "You can read more about how we approach teaching and learning AI." In Claude Code's reading, that's a link-out sentence, not a job duty: the same failure mode as the C4 abstention counterexample, where a mechanical cue stands in for meaning. **Aditya's hand spot-check verdict on this label was "agree"** (with the code), so the two readings differ and both are recorded.

## Spot-check of the code's labels

[`../audit/claim-spotcheck.md`](../audit/claim-spotcheck.md) has 8 C3/C4 labels drawn at random (seed 20261202), checked by Aditya by hand against the quoted evidence: **8 of 8 agree** with the code's label, with one recorded disagreement between Aditya and Claude Code's reading (#5).
