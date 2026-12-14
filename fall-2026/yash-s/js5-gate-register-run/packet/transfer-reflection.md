# Transfer reflection — Job-Search Agent 5

*Packet document 10 of 10 (Chapter 15). The decision is mine, as I stated it on 2026-12-13. Claude Code drafted this document from that decision and the records. Citations such as [C41] point to [the claim-to-evidence graph](../claims/CLAIM-GRAPH.md).*

## My decision: NARROW

**I will use this agent only for supervised collection and proposal.**

**Permitted:**
- **Supervised collection:** it may collect public postings from the allow-listed boards, under my supervision, within the request budget.
- **Proposals:** it may classify those postings and write a **proposal** that I review manually, in batches of at most 10.

**Not permitted:**
- **No reliance on the shortlist as current.** I do not treat the shortlist as an automatically maintained source of current approvals. It is a dated record of what I approved and what was live at that moment. Nothing more.
- **No applications, emails, messages, logins or employer contact.** The agent sends nothing to anyone.
- **No eligibility decisions.** Neither the agent nor this project decides whether Priya, or anyone, is eligible for a role. Uncertain authorization goes to a qualified person.

**Not SHIP,** because the record shows defects that make an unattended shortlist wrong:
- **The shortlist is never corrected.** After an item is added, a later refusal does not remove it, a posting that disappears is never re-checked, and a revocation takes effect only at the next apply [C41]. None of this happened in my real records, but nothing prevents it.
- **The authorization rules miss common phrasings,** such as "not able to sponsor" and "eligible for a security clearance" [C40]. Such a posting reaches me as "unknown". That is safe only because I review every item.
- **The top of the queue needed me.** The agent proposed the batch-1 postings with scores of 80, and on reading them I approved 2 of 10 [C13] [C23]. The proposal step is useful; it is not a judgment I can delegate.
- **The evaluation cannot vouch for the agent.** It agreed with me 53 of 53 times, partly because most labels were written with the agent's answer knowable [C38: unsupported].

**Not DEFER or STOP,** because the parts I keep were shown to work under supervision:
- **Inside its bounds:** the live run stayed on the allow-list and within budget [C06], JS4's independent checks passed [C08], and a real stale memory write was rejected [C09].
- **The gate refused what it should:** it added only what I approved, after checking that each posting was live [C14] [C16].
- **A changed proposal could not ride on my old approval:** in the controlled failure, the gate refused it, and the recovery needed my fresh decision [C27] [C31].
- **The independent review** found the code doing what APPROVAL.md describes for the parts I keep. It found its problems in what happens after an item is added, and in the evaluation (review: [verbatim response](../review/independent-review-2026-12-13.response.md); my verdicts: [audit-note](audit-note.md)).

**What would move me toward SHIP:**
1. **A self-correcting shortlist,** for the F4 cases, with tests and planted wrong versions.
2. **Wider authorization coverage,** with paraphrased cases labeled before I can see the agent's answer.
3. **P7 evidence:** each liveness response's hash saved with the shortlist version.
4. **Recorded reasons:** a short reason with each of my decisions.
5. **A fresh liveness check** before I act on any shortlist entry.

## One task I will hand to an agent more readily

**Bounded, checkable collection and record-keeping:**
- fetching public postings from a fixed allow-list;
- comparing them with what was seen before;
- recomputing fingerprints;
- checking that every claim in a report points to a record.

**Why I trust it there:**
- **Each step was checkable after the fact,** and the checks caught real errors. The live run's requests all matched the allow-list [C06]. The claim graph's checker caught the deliberately planted orphan claim, and a link and citation pass caught a citation off by one line.
- **A process problem was visible too:** an overlapping test run that could have mixed two evidence files was caught and regenerated, because each file was expected to show exactly 29 caught wrong versions.
- **When the agent gets this kind of work wrong, a check can show it.**

## One task I will keep practicing myself

**Judging fit, and writing labels without seeing the answer:**
- reading a posting's full text against what the candidate has actually done;
- writing evaluation labels before I know what the agent decided.

**Why:**
- **The agent's score of 80 meant little.** It came from the title, the topic and the location. I approved only two of the ten highest-ranked postings after reviewing them against Priya's fictional résumé. The approval record preserves my decisions, but it does not contain individual reasons for each decision [C13].
- **I did not practice blind labeling.** Most of my 53 labels were written with the agent's routing visible, so their agreement with it says little [C38: unsupported]. I need to label first and look second.

The rest of the packet:
- [brief](brief.md) · [data-boundary](data-boundary.md) · [action-surface map](action-surface-map.md) · [plan](plan.md) · [gates](gates.md) · [pre-mortem](pre-mortem.md) · [evidence](evidence.md) · [artifact](artifact.md) · [audit-note](audit-note.md) · **transfer-reflection**.
- Also: [SIGNOFF.md](../SIGNOFF.md).