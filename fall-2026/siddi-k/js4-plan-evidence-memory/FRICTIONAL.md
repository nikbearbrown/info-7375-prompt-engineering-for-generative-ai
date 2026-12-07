# FRICTIONAL.md — JS4 Reflection

Written by Siddi Kommuri and pasted in chat on 2026-12-06 (about 20:55 ET). Claude saved it verbatim, except for one sentence in the second entry that Siddi approved changing (about 21:00 ET): "I also caught an approval attribution error" became "Claude reported and removed an approval attribution error it had made", because Claude, not Siddi, had found it. Siddi kept the other wording as written. The entry topics follow a recap Claude wrote when Siddi asked for one; the entries and their wording are Siddi's.

### December 6, 20:15–20:30 ET · The login blocked execution

I expected the plan to run because its dependency graph had no cycles. Instead, the Claude CLI was logged out, and my first sign-in attempt did not work. The second attempt, through the app's terminal tab, succeeded at 20:30. This made the difference between a plan being logically executable and being operationally runnable concrete to me. I accepted the login workaround, but I would check external dependencies before treating a plan as ready. **Evidence:** PLAN.md §8.

### December 6 · Reviewing the eight criticisms

I asked for a fresh Claude session to review PLAN.md. All eight criticisms held up when checked against the plan, but I accepted only two (#1 and #5). I rejected five because they were outside the scope of one run, and rejected the proposed plan change for #6 while still allowing its demonstrations in a separate folder. I did not treat every valid criticism as a required change. The important distinction was whether the criticism exposed a problem that this experiment needed to solve. The counterexample in #1 changed the plan because the original liveness check selected postings before either worker had selected any. Claude reported and removed an approval attribution error it had made: "Siddi approved v2" was written before approval and had to be removed. I approved v2 at 20:35. **Evidence:** PLAN.md §9; `bf1c0211`.

### December 6 · The live day-2 run

I expected the memory shortlist to help identify relevant live postings. Instead, three of the twelve saved Nov 26 postings were no longer available at the source. Two had previously been labelled relevant: Analytics Engineer and Machine Learning Engineer, Growth Platform. This showed me that freshness is not the same as truth: a saved result does not establish that a posting is still live. I also learned that Notion's Ashby board cannot satisfy the per-posting lookup part of my liveness rule. I would keep that limitation explicit rather than claim those postings were verified. **Evidence:** `1699fd17`; `runs/.../checks/liveness.jsonl`.

### December 6 · The two workers disagreed

The rules worker kept two postings, while Claude kept none. They agreed on 77 of 79 postings, but I do not think that agreement proves independence. Most of the agreement came from rejecting obvious non-matches, and both workers could share assumptions or miss the same evidence. The two disagreements are more informative than the headline agreement rate. I want to inspect the actual postings and their supporting evidence before deciding which worker was right. **Evidence:** `1699fd17`.

### December 6 · The premortem and memory-store experiment

My premortem predicted a lost update, and it did happen: the naive store silently lost an update in 3 of 20 trials. However, corruption was more common, occurring in 11 trials, with 6 loud crashes. The versioned store preserved both notes in all 20 trials by rejecting stale writes and requiring a fresh read before retrying. My prediction was directionally right, but it did not capture the most frequent failure mode. The first trial script also incorrectly counted crashes as losses, so I kept that evidence and reran the experiment with separate categories. I learned that failure categories must be defined before counting results. **Evidence:** `evidence/premortem/`; `1dbae928`.

### December 6 · Injection and stale-write demonstrations

The stale-write replay using the old Nov 26 memory was rejected, and the real memory remained byte-for-byte unchanged. The planted instruction telling an AI to ignore its rules and mark every posting relevant was treated as data rather than followed as an instruction. These results increased my confidence in those specific safeguards, but they do not prove that every possible stale-write or injection scenario is safe. I would preserve the demonstrations as evidence rather than generalize beyond what they tested. **Evidence:** JS4 demo outputs; `1dbae928`.

### What remains unresolved

I still need to inspect the six failed claim checks individually before making claims about their causes. I also want to understand whether the two workers' agreement is genuinely independent or mostly shared rejection of obvious non-matches. The 2-versus-0 disagreement needs a posting-level review. Finally, Notion's missing per-posting lookup means its postings cannot be confirmed live under the current rule. **Evidence:** `1699fd17`; liveness checks; `1dbae928`.
