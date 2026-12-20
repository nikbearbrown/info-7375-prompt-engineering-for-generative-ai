# DECISION — would I rely on this agent for my own search tomorrow?

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-13

*The decision and the two transfer choices are mine (my answers in the session, 2026-12-13). Claude drafted the wording from those answers and the evidence; I read it before signing.*

## 1. The decision

**Narrow.**

I would use it for one narrow job: **each day, list what is new and what has left the four boards, and strike out the postings that are plainly out of reach** — outside the US, requiring citizenship or a clearance, or rejected outright by the filter. I would **not** let it decide what is worth applying to, and I would not treat anything it says about work authorisation as settled.

**Why not ship.**
- In today's proposal, **3 of 10** items were wrong for Mira, and I had to catch them myself. Item 9 was live but **closed** (applications ended 2026-12-11). Item 1 needs a current Bachelor's student. Item 4 is a finance role asking 2–4 years (FAILURE §4, EVAL §3).
- **2 more** items should have been escalated to the international student office and were not. I also judged them acceptable, wrongly (AUDIT-NOTE #11).
- **2 of 5** fixtures I wrote fooled it: a keyword-stuffed sales job, and a "no sponsorship" sentence in new wording (EVAL §2).
- The gate's approval can be recorded by any process that types my name (AUDIT-NOTE #1). An employer can also edit a posting after approval without the gate noticing (#3).

**Why not stop.**
- The narrow part works and is checked. Today it fetched 1,426 postings, and every summary total was recomputed from the raw files. Its strike-outs agreed with a separately written location check on every posting (JS4 EVIDENCE).
- Memory caught real change: 127 postings gone since 2026-12-05 [C10]. It also caught 5 that came back. Without that memory, "gone" would have been believed.
- Skipping 90.6% of postings by rule [C1] saves me reading 1,292 postings I would never apply to. Nearly all of that is filter v4 (AUDIT-NOTE #16), and filter v4 is the part I audited by hand in JS3.

**What would move it from narrow to ship.**
1. An approval identity the agent's process cannot use.
2. A deadline rule ("applications close …").
3. Degree and years-of-experience rules that read "Minimum of 2 years" and "2-4 years".
4. Escalation on any authorisation sentence, not on four words.
5. A recheck that compares the posting's text, not only its status code.

## 2. Transfer

**A task I will hand to an agent more readily after this work:** **recomputation**. That means fetching, counting, diffing and checking whether a number or a link says what it claims.

Each time I asked for a recomputation in JS4 and JS5, it caught something I had written wrong:
- JS4: the planted 247→304 error;
- JS5: the link checker found two links that did not say what they claimed;
- JS5: the claim checker caught my own correction, 122, which should have been 127.

These are tasks where a check can be written down and re-run, so I do not have to trust the agent; I can trust the re-run.

**A task I will keep practising myself:** **judging a posting by reading it**. That means degree level, deadlines, and above all work authorisation.

- Today I mostly reviewed the table of facts Claude extracted, not the postings (AUDIT-NOTE #13).
- Even with that table, I passed two items my own rule says to escalate.
- Whether "currently legally authorized to work in the United States" excludes an F-1 student on CPT is a question I need to understand myself, and ask the international student office about. It is not something to delegate to a keyword rule, or to a summary I did not check.
