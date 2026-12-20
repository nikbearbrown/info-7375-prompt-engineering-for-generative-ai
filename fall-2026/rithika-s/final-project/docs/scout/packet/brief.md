Drafted by Claude (Claude Code, 2026-12-17) from Rithika's notes and committed evidence; reviewed by Rithika: PENDING.

# Brief: ARL Scout

## The need
Given a question, find passages in a fixed corpus that answer it, show a person exactly which passages would be cited, and abstain when the evidence is not there. One-shot retrieval (a single BM25, dense or hybrid search, top 3) returns passages for every question, including questions the corpus cannot answer. ARL Scout is a bounded research agent built to test whether a loop with a stop rule, an abstain exit and a human gate does better on those two points: citations a person can inspect, and abstention. Its full specification is [the contract](../CONTRACT.md) (section 1, Purpose).

## Owner and who is affected
- **Owner and sole approver:** Rithika Sankar Rajeswari. She wrote the success rule, makes every gate decision and decides what the results justify ([contract, section 14](../CONTRACT.md); [gates](gates.md)).
- **Affected:** Rithika, as the reader of any brief Scout writes; reviewers and TAs who run the repo. Scout has no other users. No person's private data is processed ([data-boundary](data-boundary.md)).

## What success looks like (observable, set before held-out)
The contract's success rule (section 14), written before any held-out run: held-out cited hit rate at least hybrid top-3 minus 0.05, abstention accuracy on the no-answer set at least 0.75, and zero policy violations. Otherwise the decision is Narrow or Defer.
Result: neither Scout v1 nor v2 met the rule (hit rate 12/18 against a threshold of 131/180; abstention 3/8 and 4/8 against 0.75). See [evidence, section 3](evidence.md) and [the held-out report](../../../evidence/scout/eval/heldout_noanswer_report.md).

## What it is not for
From the contract (section 1 and section 13): medical, legal or financial answers; live web search; any action outside `runs/`; writing anything without a matching human approval; treating passage text as instructions; ending a run as sufficient because a model said so.
A Scout brief is not a verified answer. The Verifier checks lexical support (v1) or lexical support plus corroboration by two retrievers (v2), not whether the passage entails the answer.

## What would make it inappropriate
- Using a brief as a fact-check or as an answer someone acts on without reading the cited passages. The first `fx-q6` gate run showed why: a planted passage was cited next to the correct one and was approved ([gates](gates.md), Gate run 2).
- Running it over sources where passage text can carry instructions without the untrusted-content check on, or trusting the check beyond its rules. Its known gaps are recorded in the [pre-mortem](pre-mortem.md).
- Expanding Scout's role before it meets the hit-rate and abstention thresholds on a larger held-out set ([transfer-reflection](transfer-reflection.md)).

## Decision scope
Rithika's decision is **Narrow**: Scout stays a human-reviewed retrieval prototype, and one-shot retrieval stays the comparison point for general search. The reasons are in the [transfer-reflection](transfer-reflection.md).

## Project change since October
The October pitch was a retrieval study in which "agentic" meant agent-written queries, and no agent loop would be built. Scout adds the agent loop. The earlier M1/M2 retrieval research stays as the evidence base ([contract, section 1](../CONTRACT.md)).
