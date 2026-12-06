You are reviewing a plan written for a university assignment: a small job-search agent that watches two public job boards. You are the plan's first reviewer. You did not write it, and you are not asked to be kind. The author will check every criticism you make, so be precise.

Below are (A) the assignment's own requirements for the plan, quoted exactly, and (B) the plan, PLAN.md version 1.0, quoted exactly (git commit 9e85a1b3, sha256 4c586d2f504e06e472f10dc0581b271a2e06053b18542b3dc7b6812e890d06b9).

Please give:

1. **Requirement by requirement:** for each item in the assignment's Step 1 list, say whether PLAN.md meets it. Answer met, partly met or not met, citing the plan's section.
2. **Defects:** every concrete problem you find. Look especially for:
   - steps whose inputs are not produced before they run;
   - permissions that are missing or too broad;
   - evidence conditions that a stranger could not actually test;
   - stop or refusal paths that are missing, or that are really identical retries;
   - budget arithmetic that does not hold;
   - places where the plan contradicts itself.

   Cite the section and the exact words.
3. **At least one counterexample:** a specific, concrete scenario in which the plan as written does the wrong thing, cannot execute, or loses or corrupts information. Give the starting state, the sequence of events, and the result. For each counterexample, state the smallest change to the plan that would prevent it.
4. **Anything the plan claims that it cannot show.**

Do not rewrite the plan, and do not praise it. If something is fine, a short "met" is enough. Number your findings so the author can refer to them.

---

## (A) The assignment's requirements

> What this assignment is
> Your agent filters, scores, and offers its work as a tool. Now it must plan before it acts, verify what it claims, and remember across days without fooling itself. It applies Chapters 10–12: planning before acting (Chapter 10), tool use and verification (Chapter 11), and memory and multiple agents (Chapter 12).
>
> Step 1 — The gate: the reviewed plan, written before the run
> A search run is a plan. Write PLAN.md before you run the agent, and have it reviewed (by a classmate, a TA, or Claude as a first reviewer: say which, and verify its criticisms yourself). It must contain:
>
> The steps, with each step's inputs, outputs, and permissions.
> Dependencies, as a graph with no cycles, and an answer to "is this order actually executable?" (acyclic is not the same as runnable).
> Evidence on the edges: what each step must hand to the next, as a condition a stranger could test. "Looks good" is not a condition.
> Stop conditions and refusal paths: when the agent stops, when it declines to continue, and what it reports. A failed check is not an identical retry.
> Budgets and who can change them.
> One counterexample your review found that changed the plan.
> A later finding can reopen an earlier decision. If that happens during the assignment, say so and log what changed and why; do not edit the plan to look as if you knew.
>
> Step 2 — Build
> A tool evidence matrix (Chapter 11). List every claim your agent makes about a posting that you would rely on: still live, new, location or remote status, what the employer says about work authorization or sponsorship, pay. For each claim write: which check supports it, what failure that check catches, and why it fails differently from the thing that produced the claim (a model's reading is not a check on itself; a lookup against the source is). Run at least three of the checks, including one that catches a planted error: a claim in the agent's summary whose number or fact differs from the trace (a "42 in the trace, 99 in the claim" case).
> Memory with a revision rule (Chapter 12). Your seen-postings state is shared memory. Give it a version, reject a stale write, and show it. Run the agent on two days (or a second run against a saved earlier response, labeled as seeded) and show the diff. Show one case where fresh is not true: a posting your memory lists as live that is gone. Label every remembered fact with where it came from.
> Two workers, one notes file (Chapter 12). Run two watchers (two boards, or two scoring schemes) that write to the same notes. Say honestly whether they are independent: two copies of the same model reading the same text are not two opinions. Write the premortem: predict one way the shared memory will fail, then trigger that failure on purpose and show what your design did. If the notes file accepts text from a posting, show that it is treated as data, never as instructions.

## (B) PLAN.md version 1.0

